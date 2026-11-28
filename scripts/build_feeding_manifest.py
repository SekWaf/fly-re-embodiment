#!/usr/bin/env python3
"""Write configs/circuits/feeding_v783.json: taste, feeding-motor and walking neuron groups.

Selection rules (fixed here, before any calibration run; runs/feed-calibration/PLAN.md):

* sugar / bitter / water labellar receptor neurons: annotation ``cell_sub_class`` sugar and
  sugar/low_salt, bitter, water (the sugar and water lists equal senses_v783.json).
* MN9: ``feeding_ids`` of senses_v783.json (Shiu et al. 2024, both CB0701).
* proboscis motor neurons: cell_sub_class proboscis_motor_neuron; ingestion motor neurons:
  ingestion_motor_neuron.
* walking descending neurons: DNa01, DNa02 (steering, as in the loop), DNp09 (P9), DNg97
  (oDN1); MDN (backward) is read but never driven.
* walk-OFF candidates (Sapkal et al. 2024 name FG, BB as GABAergic neurons downstream of the
  sugar pathway that inhibit P9 / oDN1; their FlyWire IDs are only in the paper's Supplementary
  Table 3, which was not available, so candidates are found by this rule): annotated GABAergic
  (top_nt gaba), at least ``MIN_SYN`` synapses onto DNp09 or DNg97, and reachable from the sugar
  receptors in at most two synaptic steps.

    uv run --frozen python scripts/build_feeding_manifest.py
"""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path.home() / ".cache/fly-reembodiment/data"
MIN_SYN = 100


def main() -> int:
    table = (
        pd.read_csv(CACHE / "flywire_annotations.tsv", sep="\t", dtype=str)
        .drop_duplicates("root_id")
        .set_index("root_id")
    )
    con = pd.read_parquet(
        CACHE / "flywire-v783/2025_Connectivity_783.parquet",
        columns=["Presynaptic_ID", "Postsynaptic_ID", "Connectivity"],
    ).astype({"Presynaptic_ID": str, "Postsynaptic_ID": str})
    senses = json.loads((ROOT / "configs/circuits/senses_v783.json").read_text("utf-8"))
    in_data = set(con.Presynaptic_ID) | set(con.Postsynaptic_ID)

    def ids(mask) -> list:
        return sorted(i for i in table.index[mask] if i in in_data)

    sub = table.cell_sub_class.fillna("")
    typ = table.cell_type.fillna("")
    sugar = sorted(senses["taste"]["sugar_ids"])
    bitter = ids(sub == "bitter")
    water = sorted(senses["taste"]["water_ids"])
    dns = {t: ids(typ == t) for t in ("DNa01", "DNa02", "DNp09", "DNg97", "MDN")}
    sides = {t: {i: table.side[i] for i in v} for t, v in dns.items()}

    hop1 = set(con[con.Presynaptic_ID.isin(sugar)].Postsynaptic_ID) - set(sugar)
    hop2 = set(con[con.Presynaptic_ID.isin(hop1)].Postsynaptic_ID)
    reach = hop1 | hop2
    onto = con[con.Postsynaptic_ID.isin(dns["DNp09"] + dns["DNg97"])]
    syn = onto.groupby("Presynaptic_ID").Connectivity.sum()
    cand = [
        i for i, w in syn.items() if w >= MIN_SYN and table.top_nt.get(i) == "gaba" and i in reach
    ]
    walk_off = {
        i: {
            "type": table.cell_type.get(i),
            "side": table.side.get(i),
            "synapses_to_P9_oDN1": int(syn[i]),
        }
        for i in sorted(cand)
    }
    out = {
        "schema_version": 1,
        "name": "feeding_v783",
        "annotation_file": "flywire_annotations.tsv (same table as senses_v783.json)",
        "sugar_ids": sugar,
        "bitter_ids": bitter,
        "water_ids": water,
        "mn9_ids": list(senses["feeding_ids"]),
        "proboscis_motor_ids": ids(sub == "proboscis_motor_neuron"),
        "ingestion_motor_ids": ids(sub == "ingestion_motor_neuron"),
        "walking_dn_ids": dns,
        "walking_dn_sides": sides,
        "walk_off_candidates": walk_off,
        "relay_ids": sorted(hop1),
        "rule": f"GABA, >= {MIN_SYN} synapses onto DNp09/DNg97, within 2 steps of sugar receptors",
        "limitations": [
            (
                "Walk-OFF candidates are chosen by connectivity; Foxglove/Bluebell IDs were not "
                "available (Sapkal et al. 2024 Supplementary Table 3), so matching is UNVERIFIED"
            ),
            "Nerve-cord brake neurons and leg sugar neurons are absent from the brain data.",
        ],
    }
    path = ROOT / "configs/circuits/feeding_v783.json"
    path.write_text(json.dumps(out, indent=1), "utf-8")
    print(
        path,
        {k: len(v) for k, v in out.items() if isinstance(v, (list, dict))},
        json.dumps(walk_off, indent=1),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
