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
import inspect
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ANNOTATIONS = Path.home() / ".cache/fly-reembodiment/data/flywire_annotations.tsv"
ANNOTATIONS_SHA256 = "b214970b55d2fbe0853bba536fdcb9e28730f4eb7ab06f600491df795da683cd"
DERIVED = Path.home() / ".cache/fly-reembodiment/derived"


def bilateral_balance_factors(dataset_path: Path, annotations_path: Path = ANNOTATIONS):
    """Per-row weight factors (in connectivity-file row order) and a summary report."""
    factors, report, _ = _balance_cached(dataset_path, annotations_path)
    return factors, report


def one_sided_rows(dataset_path: Path, annotations_path: Path = ANNOTATIONS):
    """Rows (connectivity-file order) in input groups that exist on one side only.

    A group is (postsynaptic type, presynaptic type, same/opposite/midline, sign) per
    postsynaptic side; ``bilateral_balance_factors`` cannot equalize a group whose
    mirror group is empty, so these rows keep any left/right asymmetry they carry.
    """
    return _balance_cached(dataset_path, annotations_path)[2]


def _balance_cached(dataset_path: Path, annotations_path: Path):
    """``_balance`` stored on disk: about 10 minutes of pandas work becomes a 1 s load.

    The key covers the connectivity and completeness files (size and modification time),
    the annotation table's content hash (checked inside ``_balance``) and the source code
    of ``_balance`` itself, so any change recomputes.
    """
    dataset_path = Path(dataset_path).expanduser()
    stamp = [
        (f.name, f.stat().st_size, f.stat().st_mtime_ns)
        for f in (
            dataset_path / "2025_Connectivity_783.parquet",
            dataset_path / "2025_Completeness_783.csv",
            Path(annotations_path),
        )
    ]
    key = hashlib.sha256(
        json.dumps([stamp, ANNOTATIONS_SHA256, inspect.getsource(_balance)]).encode()
    ).hexdigest()[:16]
    path = DERIVED / f"bilateral-balance-{key}.npz"
    if path.exists():
        saved = np.load(path, allow_pickle=False)
        return saved["factors"], json.loads(str(saved["report"])), saved["one_sided"]
    factors, report, one_sided = _balance(dataset_path, annotations_path)
    DERIVED.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.stem}.{os.getpid()}.tmp.npz")
    np.savez(tmp, factors=factors, one_sided=one_sided, report=json.dumps(report, default=str))
    tmp.replace(path)
    return factors, json.loads(json.dumps(report, default=str)), one_sided


def _balance(dataset_path: Path, annotations_path: Path):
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
    one_sided = np.zeros(len(con), dtype=bool)
    flag = pd.Series(True, index=unmatched.index, name="one_sided")
    hit = frame[keys].join(flag, on=keys)["one_sided"].fillna(False).to_numpy(dtype=bool)
    one_sided[np.flatnonzero(lateral)] = hit
    return factors, report, one_sided


def ipsilateral_orn_pairs(dataset_path: Path, annotations_path: Path = ANNOTATIONS):
    """(pre, post) root-ID pairs from every annotated ORN to partners on its own side."""
    dataset_path = Path(dataset_path).expanduser()
    digest = hashlib.sha256(Path(annotations_path).read_bytes()).hexdigest()
    if digest != ANNOTATIONS_SHA256:
        raise ValueError(f"Annotation table hash mismatch: {digest}")
    ann = pd.read_csv(annotations_path, sep="	", dtype=str).set_index("root_id")
    con = pd.read_parquet(
        dataset_path / "2025_Connectivity_783.parquet",
        columns=["Presynaptic_ID", "Postsynaptic_ID"],
    ).astype(str)
    orn_side = ann.side[ann.cell_type.fillna("").str.startswith("ORN_")]
    orn_side = orn_side[orn_side.isin(["left", "right"])]
    con = con[con.Presynaptic_ID.isin(orn_side.index)]
    same = (
        ann.side.reindex(con.Postsynaptic_ID).to_numpy()
        == orn_side.reindex(con.Presynaptic_ID).to_numpy()
    )
    return list(zip(con.Presynaptic_ID[same], con.Postsynaptic_ID[same], strict=True))


def type_pairs(
    dataset_path: Path, pre_type: str, post_type: str, annotations_path: Path = ANNOTATIONS
):
    """(pre, post) root-ID pairs of every connection from one cell type to another."""
    dataset_path = Path(dataset_path).expanduser()
    digest = hashlib.sha256(Path(annotations_path).read_bytes()).hexdigest()
    if digest != ANNOTATIONS_SHA256:
        raise ValueError(f"Annotation table hash mismatch: {digest}")
    ann = pd.read_csv(annotations_path, sep="\t", dtype=str).set_index("root_id")
    cell_type = ann.cell_type.fillna("")
    pre, post = set(ann.index[cell_type == pre_type]), set(ann.index[cell_type == post_type])
    if not pre or not post:
        raise ValueError(f"no neurons of type {pre_type!r} or {post_type!r}")
    con = pd.read_parquet(
        dataset_path / "2025_Connectivity_783.parquet",
        columns=["Presynaptic_ID", "Postsynaptic_ID"],
    ).astype(str)
    con = con[con.Presynaptic_ID.isin(pre) & con.Postsynaptic_ID.isin(post)]
    return list(zip(con.Presynaptic_ID, con.Postsynaptic_ID, strict=True))
