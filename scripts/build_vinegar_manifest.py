#!/usr/bin/env python3
"""Write the six-glomerulus vinegar circuit manifest from the pinned annotation table.

Semmelhack & Wang 2009 (Nature, PMC2702439) imaged apple cider vinegar at
3 ppm: it excites six glomeruli, DM1, DM4 and DP1m robustly and DM2, VA2 and VM2 to
varying degrees; DM1 and VA2 drive attraction. The two-glomerulus manifest
(olfactory_vinegar_v783.json) keeps only DM1 and VA2. This one drives the receptor
neurons of all six; readouts and steering neurons are copied from it unchanged. Every
glomerulus is driven at the same rate, which is a simplification: their measured
responses differ in strength.

    uv run --frozen python scripts/build_vinegar_manifest.py
"""

import json
from pathlib import Path

from fly_reembodiment.brain import antennal_lobe as al

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
BASE = Path("configs/circuits/olfactory_vinegar_v783.json")
OUTPUT = Path("configs/circuits/olfactory_vinegar6_v783.json")
GLOMERULI = ("DM1", "DM4", "DP1m", "DM2", "VA2", "VM2")


def main() -> int:
    base = json.loads(BASE.read_text("utf-8"))
    table = al.load_annotations(DATASET)
    types = [f"ORN_{g}" for g in GLOMERULI]
    inputs = {
        side: sorted(table.index[table.cell_type.isin(types) & (table.side == side)])
        for side in ("left", "right")
    }
    manifest = {
        **base,
        "name": "vinegar_odor_six_glomeruli_steering_v783",
        "annotation_source": base["annotation_source"]
        | {"selection": f"cell_type in {{{', '.join(types)}}}; side column taken as antenna"},
        "input_citation": "Semmelhack & Wang 2009, Nature, PMC2702439: apple cider "
        "vinegar at 3 ppm excites DM1, DM4, DP1m robustly and DM2, VA2, VM2 to varying "
        "degrees; DM1 and VA2 drive attraction",
        "input_ids": inputs,
        "limitations": [
            *base["limitations"],
            "All six glomeruli are driven at the same rate; measured responses differ",
        ],
    }
    OUTPUT.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print({side: len(ids) for side, ids in inputs.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
