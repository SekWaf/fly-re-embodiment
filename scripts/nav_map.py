#!/usr/bin/env python3
"""Build and check the EPG heading map and save it (runs/nav-map/compass_map.json).

    uv run --frozen python scripts/nav_map.py --output "C:/My Projects (AW)/fly-re-embodiment/runs/nav-map"

Also prints each PFL3 neuron's heading phase and the goal-side inputs' phases (the ring is
defined only up to rotation and direction).
"""

import argparse
import json
from pathlib import Path

import numpy as np

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    args = parser.parse_args()
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain import compass

    table = al.load_annotations(args.dataset)
    ct = table.cell_type.fillna("")
    rows = al.load_rows(args.dataset)
    cx = set(table.index[table.cell_class == "CX"])
    rows = rows[rows.pre.isin(cx) & rows.post.isin(cx)]
    cmap = compass.build_compass_map(table, rows)
    checks = compass.ring_checks(cmap, table, rows)
    phases = {}
    for ty in ("PFL3", "PFL2", "PFL1"):
        ids = sorted(table.index[ct == ty])
        ang, conc, tot = compass.input_phase(cmap, rows, ids)
        phases[ty] = {
            i: {
                "side": table.side[i],
                "phase_deg": round(float(np.degrees(a)), 1),
                "conc": round(float(c), 3),
                "epg_syn": int(t),
            }
            for i, a, c, t in zip(ids, ang, conc, tot, strict=True)
        }
    out = {
        "method": "scripts/nav_map.py; src/fly_reembodiment/brain/compass.py",
        "group_sizes": cmap.group_sizes,
        "ring_order_labels": cmap.order,
        "members": cmap.members,
        "phase_deg": [round(float(np.degrees(p)), 2) for p in cmap.phase_rad],
        "checks": checks,
        "input_phase": phases,
    }
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "compass_map.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps({k: out[k] for k in ("group_sizes", "checks")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
