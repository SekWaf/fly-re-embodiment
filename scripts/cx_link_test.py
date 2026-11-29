#!/usr/bin/env python3
"""Does the separate compass model's PFL3 output reach the brain's steering neurons?
(runs/cx-link/PLAN.md)

Open loop. The loop brain (scripts/feed_closed_test.py config, with the walking stand-in on
DNa01/DNa02) or the source brain; the brain's PFL3 neurons are driven at the rates the
compass model gives (cx_model: symmetric 12.7 Hz, turn-left 16.0/9.3 Hz, turn-right 9.3/16.0);
odor off or on (vinegar circuit inputs at 100 Hz). 1 s per condition, run back to back on one
brain (the loop brain's model changes would be undone by a reset), first 0.3 s left out.

    uv run --frozen python scripts/cx_link_test.py run --brain loop --seed 950
    uv run --frozen python scripts/cx_link_test.py judge
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
ROOT = Path("runs/cx-link")
PATTERNS = {"none": None, "sym": (12.7, 12.7), "left": (16.0, 9.3), "right": (9.3, 16.0)}
TYPES = ("DNa02", "DNa03", "DNa01", "PFL3")
DUR_S, SETTLE_S, CHUNK_S = 1.0, 0.3, 0.02


def run(brain_kind: str, seed: int) -> None:
    from feed_closed_test import config as loop_config

    from fly_reembodiment import foraging
    from fly_reembodiment.brain import antennal_lobe as al

    table = al.load_annotations(DATASET)
    ct = table.cell_type.fillna("")
    ids = {
        f"{t}_{s}": sorted(table.index[(ct == t) & (table.side == s)])
        for t in TYPES
        for s in ("left", "right")
    }
    c = loop_config("none", seed)
    if brain_kind == "source":
        for k in ("brain_balance", "ipsi_boost", "antennal_lobe", "receptor_factor"):
            c.pop(k, None)
        c["drop_one_sided"] = False
    extra = sorted({x for v in ids.values() for x in v})
    brain, circuit = foraging.make_brain(c, DATASET, extra_readouts=extra)
    dn = list(circuit["steering_ids"]["left"]) + list(circuit["steering_ids"]["right"])
    stim_dn = {}
    if brain_kind == "loop":  # parts.WalkingStateDrive as in the loop
        brain.set_drive_weight(dn, 2.0, label="DN background drive")
        stim_dn = dict.fromkeys(dn, float(c["dn_drive_hz"]))
    orn = list(circuit["input_ids"]["left"]) + list(circuit["input_ids"]["right"])
    rows = []
    for odor in (0, 1):
        for name, pat in PATTERNS.items():
            stim = dict(stim_dn)
            if odor:
                stim.update(dict.fromkeys(orn, 100.0))
            if pat is not None:  # turn-left population = right-soma PFL3 (axons to left DNs)
                stim.update(dict.fromkeys(ids["PFL3_right"], pat[0]))
                stim.update(dict.fromkeys(ids["PFL3_left"], pat[1]))
            counts = dict.fromkeys(ids, 0)
            n = 0
            for k in range(round(DUR_S / CHUNK_S)):
                rates = brain.step(CHUNK_S, stim)
                if (k + 1) * CHUNK_S <= SETTLE_S + 1e-9:
                    continue
                for key, members in ids.items():
                    counts[key] += np.mean([rates[x] for x in members]) * CHUNK_S
                n += 1
            row = {"brain": brain_kind, "seed": seed, "odor": odor, "pattern": name}
            row |= {k: round(v / (n * CHUNK_S), 2) for k, v in counts.items()}
            rows.append(row)
            print(json.dumps(row), flush=True)
    out = ROOT / f"{brain_kind}{seed}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "rows.json").write_text(json.dumps(rows, indent=1), "utf-8")


def judge() -> dict:
    rows = []
    for f in sorted(ROOT.glob("*/rows.json")):
        rows += json.loads(f.read_text("utf-8"))
    out = {"rows": len(rows), "by": {}}
    for kind in sorted({r["brain"] for r in rows}):
        for odor in (0, 1):
            sel = [r for r in rows if r["brain"] == kind and r["odor"] == odor]
            seeds = sorted({r["seed"] for r in sel})
            diff = {}
            for p in PATTERNS:
                diff[p] = {
                    t: [
                        next(
                            r[f"{t}_left"] - r[f"{t}_right"]
                            for r in sel
                            if r["seed"] == s and r["pattern"] == p
                        )
                        for s in seeds
                    ]
                    for t in ("DNa02", "DNa03", "DNa01", "PFL3")
                }
            effect = [
                a - b for a, b in zip(diff["left"]["DNa02"], diff["right"]["DNa02"], strict=True)
            ]
            out["by"][f"{kind}/odor{odor}"] = {
                "seeds": seeds,
                "dna02_left_minus_right": diff,
                "dna02_turn_effect_hz": effect,
                "yaw_pred_deg_s": [
                    round(4 * a + 1 * (b - c), 1)
                    for a, b, c in zip(
                        effect,
                        diff["left"]["DNa01"],
                        diff["right"]["DNa01"],
                        strict=True,
                    )
                ],
                "met": sum(e >= 10 for e in effect) >= 3,
            }
    (ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out, indent=1))
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--brain", choices=("loop", "source"), required=True)
    r.add_argument("--seed", type=int, required=True)
    sub.add_parser("judge")
    a = p.parse_args()
    run(a.brain, a.seed) if a.cmd == "run" else judge()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
