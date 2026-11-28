#!/usr/bin/env python3
"""Leg taste neurons that reach the brain, by side: configs/circuits/leg_taste_v783.json.

FlyWire v783 annotation: super_class sensory_ascending, cell_class gustatory (types LgAG1-9,
Schlegel et al. 2024 SA_VTV_*), axons entering through the cervical connective. Their taste
modality is not annotated (literature check 2026-11-27: tarsal Gr5a sugar axons end in the
nerve cord; some Gr61a+ tarsal axons ascend; Thoma et al. 2016, Kohatsu et al. 2022).
The brain side is taken as the leg's side (assumption: ascending ipsilaterally, UNVERIFIED).

    uv run --frozen python scripts/build_leg_taste_manifest.py
"""

import json
from pathlib import Path

import pandas as pd

TABLE = Path.home() / ".cache/fly-reembodiment/data/flywire_annotations.tsv"
IDS = Path.home() / ".cache/fly-reembodiment/data/flywire-v783/2025_Completeness_783.csv"


def main() -> int:
    t = pd.read_csv(TABLE, sep="\t", dtype=str).drop_duplicates("root_id")
    legs = t[(t.super_class == "sensory_ascending") & (t.cell_class == "gustatory")]
    simulated = set(pd.read_csv(IDS, dtype=str).iloc[:, 0])
    legs = legs[legs.root_id.isin(simulated)]
    manifest = {
        "description": "Leg gustatory neurons ascending to the brain (LgAG1-9), by side",
        "source": "flywire_annotations.tsv: super_class sensory_ascending, cell_class gustatory",
        "assumption": "brain side = leg side (UNVERIFIED); taste modality not annotated",
        "screen": "runs/leg-taste-screen: none of LgAG1-9 drives MN9 in the model (0 Hz)",
        "ids": {side: sorted(legs.root_id[legs.side == side]) for side in ("left", "right")},
        "types": {
            side: sorted(set(legs.cell_type[legs.side == side])) for side in ("left", "right")
        },
    }
    out = Path("configs/circuits/leg_taste_v783.json")
    out.write_text(json.dumps(manifest, indent=1), "utf-8")
    print(out, {s: len(v) for s, v in manifest["ids"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
