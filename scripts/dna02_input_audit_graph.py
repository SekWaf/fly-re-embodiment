#!/usr/bin/env python3
"""Export DNa02 input anatomy using the archived MaleCNS assay settings. No simulation."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa

from fly_reembodiment import hunger
from fly_reembodiment.brain import antennal_lobe, malecns


MANIFEST = Path("runs/hungry-pilot/active-24001/manifest.json")
OUTPUT = Path("runs/orchestra/r6/dna02-input-audit")
ANNOTATIONS = ["group", "superclass", "class", "type", "flywireType", "nt"]
GROUPS = ["ascending", "PFL", "LAL", "descending", "sensory", "other"]
LEG_NERVES = ("ProLN", "MesoLN", "MetaLN", "DProN", "VProN", "ProAN")


def anatomy(config):
    dataset = Path(config["dataset_path"])
    table = malecns.annotations(dataset)
    nt = pd.read_feather(
        malecns.checked_file(dataset, malecns.TRANSMITTERS), columns=["body", "consensus_nt"]
    )
    nt["body"] = nt.body.astype(str)
    table["nt"] = nt.set_index("body").consensus_nt.reindex(table.index)
    signs = table.nt.map(malecns.SIGNS).fillna(0).to_numpy(np.int8)
    index = pd.Index(table.index.astype(np.int64))
    with pa.memory_map(str(malecns.checked_file(dataset, malecns.CONNECTIONS)), "r") as handle:
        pre, post, weight, omitted = malecns._signed_connections(pa.ipc.open_file(handle), index, signs)
    if config.get("malecns_mirror_repair", True):
        pre, post, weight, _ = malecns.mirror_repair_edges(table, pre, post, weight)
    mirrored_types = malecns.MISSING_TWINS if config.get("malecns_mirror_missing", True) else ()
    mirrored_types += tuple(config.get("malecns_mirror_extra", ()))
    if mirrored_types:
        table, pre, post, weight, _ = malecns.mirror_missing_cells(
            table, pre, post, weight, types=mirrored_types
        )
    if config.get("malecns_mirror_antenna_wind", False):
        table, pre, post, weight, _ = malecns.mirror_antenna_wind_cells(table, pre, post, weight)
    # The atlas group ID was used by the mirror routines above.
    table["group"] = assign_groups(table)
    return table, pre, post, weight, omitted


def assign_groups(table):
    def named(prefix):
        return table.type.str.startswith(prefix, na=False) | table.flywireType.str.startswith(prefix, na=False)

    return np.select(
        [
            table.superclass.eq("ascending_neuron"),
            named("PFL"),
            named("LAL"),
            table.superclass.str.startswith("descending_neuron", na=False),
            table.superclass.str.contains("sensory", na=False),
        ],
        GROUPS[:-1],
        default="other",
    )


def edge_table(table, pre, post, weight, config):
    ids = table.index.to_numpy()
    edges = pd.DataFrame({"pre": ids[pre], "post": ids[post], "signed_synapses": weight})
    rows = edges.assign(excitatory=weight > 0, synapses=np.abs(weight))
    factors, _ = antennal_lobe.variant_factors(
        rows, table.rename(columns={"class": "cell_class"}), config.get("antennal_lobe", "source"),
        float(config.get("receptor_factor", 1.0)), float(config.get("al_feedback_scale", 1.0)),
    )
    scaled = weight * factors
    hours = config.get("taste_hunger_hours")
    if hours is not None:
        scaled[table.type.isin(hunger.SWEET_TYPES).to_numpy()[pre]] *= hunger.sweet_gain(hours)
    hours = config.get("hunger_hours")
    if hours is not None:
        for glomerulus, gain in hunger.gains(hours).items():
            scaled[table.cell_type.eq(f"ORN_{glomerulus}").to_numpy(dtype=bool, na_value=False)[pre]] *= gain
    return edges.assign(weight=scaled).loc[scaled != 0]


def write_table(data, out, filename):
    data.to_csv(out / filename, sep="\t", index=False, float_format="%.9g")


def node_ids_sha256(ids):
    return hashlib.sha256("\n".join(ids).encode()).hexdigest()


def write_inventory(table, pre, post, out):
    sensory = table.superclass.str.contains("sensory", na=False)
    sweet_ids = {body for ids in malecns.circuit(table)["leg_sugar_ids"].values() for body in ids}
    counts = table.assign(
        leg_nerve=sensory & table.entryNerve.isin(LEG_NERVES),
        proprioceptive=table["class"].eq("mechanosensory_proprioceptive"),
        wired_sweet=table.index.isin(sweet_ids),
        signed_in=np.bincount(post, minlength=len(table)) > 0,
        signed_out=np.bincount(pre, minlength=len(table)) > 0,
    )
    summary = counts.groupby("superclass").agg(
        nodes=("superclass", "size"), signed_in=("signed_in", "sum"), signed_out=("signed_out", "sum"),
        leg_nerve_sensory=("leg_nerve", "sum"), proprioceptive=("proprioceptive", "sum"),
        body_wired_sweet=("wired_sweet", "sum"),
    )
    write_table(summary.reset_index(), out, "superclasses.tsv")
    leg = counts.loc[counts.leg_nerve].groupby(["entryNerve", "superclass", "class"], dropna=False)
    write_table(leg.agg(nodes=("leg_nerve", "size"), signed_out=("signed_out", "sum"),
                        body_wired_sweet=("wired_sweet", "sum")).reset_index(), out, "leg_nerves.tsv")


def audit(config, out, top):
    table, pre, post, weight, omitted = anatomy(config)
    targets = table.loc[table.type.eq("DNa02")]
    if sorted(targets.side) != ["left", "right"]:
        raise ValueError("Expected exactly one DNa02 per side")
    mask = np.isin(post, table.index.get_indexer(targets.index))
    direct = edge_table(table, pre[mask], post[mask], weight[mask], config)
    direct = direct.join(table[ANNOTATIONS + ["side", "entryNerve"]], on="pre")
    direct["target_side"] = direct.post.map(targets.side)
    direct["sign"] = np.where(direct.weight > 0, "+", "-")
    direct = direct.assign(abs_weight=direct.weight.abs())
    direct = direct.sort_values(["target_side", "abs_weight"], ascending=[True, False]).drop(columns="abs_weight")

    labels = ["target_side", "sign", *ANNOTATIONS]
    types = direct.groupby(labels, dropna=False).agg(
        cells=("pre", "nunique"), weight=("weight", "sum"), signed_synapses=("signed_synapses", "sum")
    ).reset_index()
    types = types.sort_values("weight", ascending=False, key=lambda s: s.abs(), kind="stable")
    types["rank_by_side_sign"] = types.groupby(["target_side", "sign"]).cumcount() + 1
    ranked = direct.merge(types[labels + ["rank_by_side_sign"]], on=labels, validate="many_to_one")
    relays = ranked.loc[ranked.rank_by_side_sign <= top, ["pre", "post", "target_side", "weight"]]
    relays = relays.rename(columns={"pre": "relay", "post": "target", "weight": "relay_weight"})

    mask = np.isin(post, table.index.get_indexer(relays.relay.unique()))
    incoming = edge_table(table, pre[mask], post[mask], weight[mask], config)
    paths = incoming.rename(columns={"post": "relay"}).merge(relays, on="relay")
    paths = paths.join(table[ANNOTATIONS + ["side", "entryNerve"]], on="pre")
    paths = paths.join(table[ANNOTATIONS + ["side"]].add_prefix("relay_"), on="relay")
    paths["sign"] = np.where(paths.weight > 0, "+", "-")
    paths["relay_sign"] = np.where(paths.relay_weight > 0, "+", "-")
    paths["product"] = paths.weight * paths.relay_weight
    path_keys = labels + ["relay_sign", *[f"relay_{key}" for key in ANNOTATIONS]]
    path_types = paths.groupby(path_keys, dropna=False).agg(
        cells=("pre", "nunique"), paths=("pre", "size"), product=("product", "sum")
    ).reset_index().sort_values("product", ascending=False, key=lambda s: s.abs())

    write_table(ranked, out, "direct_cells.tsv")
    write_table(types, out, "direct_types.tsv")
    write_table(paths, out, "two_hop_paths.tsv")
    write_table(path_types, out, "two_hop_types.tsv")
    write_inventory(table, pre, post, out)
    metadata = {
        "nodes": len(table), "node_ids_sha256": node_ids_sha256(table.index),
        "manifest_sha256": hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
        "excluded_unknown_sign_rows": omitted, "top_types_per_side_and_sign": top,
    }
    (out / "graph.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"{len(table):,} nodes, {len(pre):,} signed edge rows before weight masks, "
          f"{omitted:,} annotated-endpoint rows omitted for unknown fast sign")
    print(f"{len(direct):,} direct edge rows, {len(types):,} direct side/sign/type rows, "
          f"{len(paths):,} two-hop paths, {len(path_types):,} two-hop side/sign/type rows")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUTPUT)
    parser.add_argument("--top", type=int, default=5, help="Relay types per DNa02 side and input sign")
    args = parser.parse_args()
    if args.top < 1:
        parser.error("--top must be positive")
    config = json.loads(MANIFEST.read_bytes())["config"]
    if config.get("al_gap_total", 0.0) or config.get("orn_depression"):
        raise ValueError("This audit expects static chemical weights")
    args.out.mkdir(parents=True, exist_ok=True)
    audit(config, args.out, args.top)


if __name__ == "__main__":
    main()
