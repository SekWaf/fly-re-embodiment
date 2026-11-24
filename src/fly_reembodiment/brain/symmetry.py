"""Type-level left/right balancing of connection weights: a sensitivity experiment.

The FlyWire v783 brain is one animal and is not perfectly bilaterally symmetric. To
ask whether an asymmetry drives a result, this module computes one multiplicative
factor per connection row so that, for every annotated cell type with members on
both sides, the left and right copies receive the same average input from each
presynaptic group. A group is (presynaptic cell type, or "untyped" plus super class;
same, opposite or midline side relative to the receiving neuron; sign).

Rows are only rescaled, never created or deleted. A group that reaches one side's
copies but not the other's cannot be balanced; its weight is reported as unmatched.
Neurons without a type, or on the midline, keep their inputs. The connectivity file
on disk is not changed, and the result is a model variant, not fly data.
"""

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

ANNOTATIONS = Path.home() / ".cache/fly-reembodiment/data/flywire_annotations.tsv"
ANNOTATIONS_SHA256 = "b214970b55d2fbe0853bba536fdcb9e28730f4eb7ab06f600491df795da683cd"


def bilateral_balance_factors(dataset_path: Path, annotations_path: Path = ANNOTATIONS):
    """Per-row weight factors (in connectivity-file row order) and a summary report."""
    dataset_path = Path(dataset_path).expanduser()
    digest = hashlib.sha256(Path(annotations_path).read_bytes()).hexdigest()
    if digest != ANNOTATIONS_SHA256:
        raise ValueError(f"Annotation table hash mismatch: {digest}")
    ids = pd.read_csv(dataset_path / "2025_Completeness_783.csv", dtype=str).iloc[:, 0]
    ann = pd.read_csv(annotations_path, sep="\t", dtype=str).set_index("root_id")
    ann = ann.reindex(ids.tolist())
    side = ann.side.fillna("na").to_numpy()
    kind = np.where(
        ann.cell_type.notna(),
        ann.cell_type.fillna("").to_numpy(),
        "untyped " + ann.super_class.fillna("unknown").to_numpy(),
    )
    typed = ann.cell_type.notna().to_numpy()

    con = pd.read_parquet(
        dataset_path / "2025_Connectivity_783.parquet",
        columns=["Presynaptic_Index", "Postsynaptic_Index", "Connectivity", "Excitatory"],
    )
    pre = con.Presynaptic_Index.to_numpy()
    post = con.Postsynaptic_Index.to_numpy()
    strength = con.Connectivity.to_numpy(dtype=float)
    pre_side, post_side = side[pre], side[post]
    lateral = np.isin(post_side, ["left", "right"]) & typed[post]
    relation = np.where(
        pre_side == post_side,
        "same",
        np.where(np.isin(pre_side, ["left", "right"]), "opposite", "midline"),
    )
    frame = pd.DataFrame(
        {
            "post_type": kind[post],
            "post_side": post_side,
            "group": kind[pre],
            "relation": relation,
            "sign": con.Excitatory.to_numpy(),
            "strength": strength,
        }
    )[lateral]
    members = (
        pd.DataFrame({"post_type": kind, "post_side": side})[typed].value_counts().rename("members")
    )
    keys = ["post_type", "group", "relation", "sign"]
    totals = frame.groupby([*keys, "post_side"])["strength"].sum().rename("total").reset_index()
    totals = totals.join(members, on=["post_type", "post_side"])
    totals["mean"] = totals.total / totals.members
    wide = totals.pivot_table(index=keys, columns="post_side", values="mean", fill_value=0.0)
    type_sides = members.unstack(fill_value=0)
    has_both = type_sides[(type_sides.get("left", 0) > 0) & (type_sides.get("right", 0) > 0)]
    wide = wide[wide.index.get_level_values("post_type").isin(has_both.index)]
    matched = (wide.left > 0) & (wide.right > 0)
    target = (wide.left + wide.right) / 2
    factor_table = pd.DataFrame(
        {
            "left": np.where(matched, target / wide.left.where(wide.left > 0, 1), 1.0),
            "right": np.where(matched, target / wide.right.where(wide.right > 0, 1), 1.0),
        },
        index=wide.index,
    ).stack()
    factor_table.index = factor_table.index.set_names([*keys, "post_side"])
    row_factor = (
        frame[[*keys, "post_side"]]
        .join(factor_table.rename("factor"), on=[*keys, "post_side"])["factor"]
        .fillna(1.0)
        .to_numpy()
    )
    factors = np.ones(len(con))
    factors[np.flatnonzero(lateral)] = row_factor

    unmatched = wide[~matched]
    unmatched_strength = float(
        (
            unmatched.left.mul(type_sides.left.reindex(unmatched.index.get_level_values(0)).values)
            + unmatched.right.mul(
                type_sides.right.reindex(unmatched.index.get_level_values(0)).values
            )
        ).sum()
    )
    report = {
        "rows": len(con),
        "rows_rescaled": int(np.sum(~np.isclose(factors, 1.0))),
        "synapse_count_total": float(strength.sum()),
        "synapse_count_in_balanced_groups": float(
            strength[lateral][~np.isclose(row_factor, 1.0)].sum()
        ),
        "unmatched_one_sided_synapse_count": unmatched_strength,
        "factor_percentiles_1_50_99": np.percentile(factors[lateral], [1, 50, 99]).tolist(),
        "neurons_with_counterpart_type": int(has_both.values.sum()),
        "annotation_sha256": digest,
    }
    return factors, report
