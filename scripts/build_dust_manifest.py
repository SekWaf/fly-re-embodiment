#!/usr/bin/env python3
"""Write the dust input manifest: Johnston's organ C and E neurons of both antennae.

The grooming circuit (configs/circuits/grooming_ce_v783.json) drives 69 left-antenna
JON-CE neurons. Dust in the food scene lands on the whole head, so this manifest lists
every neuron whose pinned annotation cell type starts with JO-C or JO-E, on both sides.
Whole-brain check (0.5 s, seeds 0-1, balanced brain with the cut antennal lobe at
receptor x0.16): 200 Hz on these inputs gave aDN1 12-22 Hz; 100 Hz gave 0 Hz. The left
69 alone gave 0 Hz in the balanced brain.

    uv run --frozen python scripts/build_dust_manifest.py
"""

import json
from pathlib import Path

from fly_reembodiment.brain import antennal_lobe as al

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
BASE = Path("configs/circuits/grooming_ce_v783.json")
OUTPUT = Path("configs/circuits/dust_jo_ce_both_v783.json")


def main() -> int:
    base = json.loads(BASE.read_text("utf-8"))
    table = al.load_annotations(DATASET)
    jo = table.cell_type.fillna("").str.match(r"^JO-(C|E)")
    sides = {side: int((jo & (table.side == side)).sum()) for side in ("left", "right")}
    inputs = sorted(table.index[jo & table.side.isin(("left", "right"))])
    manifest = {
        "name": "dust_jo_ce_both_antennae_v783",
        "schema_version": base["schema_version"],
        "connectome_version": base["connectome_version"],
        "dataset_kind": base["dataset_kind"],
        "annotation_source": base["annotation_source"]
        | {"selection": "cell_type matches ^JO-(C|E); side in {left, right}"},
        "input_ids": [str(i) for i in inputs],
        "input_counts": sides,
        "readout_ids": base["readout_ids"],
        "readout_labels": base["readout_labels"],
        "limitations": [
            (
                "All JO-C and JO-E neurons fire at the same rate while dusty; real dust "
                "would bend the antennae unevenly"
            ),
            "Selected by annotation cell type only; no check that every one reaches aDN1",
        ],
    }
    OUTPUT.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(sides, len(inputs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
