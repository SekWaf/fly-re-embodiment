#!/usr/bin/env python3
"""Score the outside-audit lean diagnostics (plan: docs/tracks/lean-symmetry-PLAN.md).

    PYTHONPATH=src .venv/Scripts/python.exe scripts/lean_audit_score.py runs/outside-audit s1-baseline s1-balance ...

The first folder name is the baseline. Prints, per arm folder: lean (left DNa02 - right DNa02 in
"both" minus "none") mean +/- SE over seeds, the Welch comparison with baseline, the plan's rules
(a)-(c), the input check, and left/right spikes of the cell types on the two traced paths.
"""

import json
import sys
from pathlib import Path

import numpy as np

TYPES = ("CB0683", "LAL011", "LHPD2a1", "LHCENT2", "SMP177", "CRE011", "SIP022", "AOTU019", "PS322",
         "DNae007", "DNg75", "DNa06", "DNa11")
DATASET = Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0")


def load(folder):
    data = json.loads((folder / "trials.json").read_text(encoding="utf-8"))
    rows = data["rows"]
    seeds = sorted({r["seed"] for r in rows})
    by = {(r["seed"], r["arm"]): r for r in rows}
    return data, rows, seeds, by


def mean_se(x):
    x = np.asarray(x, dtype=float)
    return float(x.mean()), float(x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 1 else float("nan")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    root, names = Path(argv[0]), argv[1:]
    type_index = None
    out = {}
    base = None
    for name in names:
        folder = root / name
        if not (folder / "trials.json").exists():
            print(f"{name}: not finished")
            continue
        data, rows, seeds, by = load(folder)
        arms = sorted({r["arm"] for r in rows})

        def col(arm, key):
            return np.array([by[(s, arm)][key] for s in seeds], dtype=float)

        lean = (col("both", "DNa02_left") - col("both", "DNa02_right")) - (
            col("none", "DNa02_left") - col("none", "DNa02_right"))
        m, se = mean_se(lean)
        res = {"n": len(seeds), "seeds": seeds, "lean": m, "lean_se": se, "lean_sd": float(lean.std(ddof=1)),
               "replicate_identical": data["replicate_identical"]}
        for arm in arms:
            for key in ("DNa02_left", "DNa02_right", "receptor_left", "receptor_right",
                        "relay_DM1_VA2_left", "relay_DM1_VA2_right", "walk_left", "walk_right"):
                res[f"{arm}:{key}"] = float(col(arm, key).mean())
        res["total_both"] = res["both:DNa02_left"] + res["both:DNa02_right"]
        res["relay_both"] = res["both:relay_DM1_VA2_left"] + res["both:relay_DM1_VA2_right"]
        if (folder / "all_counts.npz").exists():
            z = np.load(folder / "all_counts.npz")
            counts, ids = z["counts"], z["neuron_ids"].astype(str)
            if type_index is None:
                from fly_reembodiment.brain import malecns

                t = malecns.annotations(DATASET)
                kind = t.type.reindex(ids).fillna("").to_numpy(dtype=object)
                side = t.side.reindex(ids).to_numpy(dtype=object)
                kind[ids == "9000527409"], side[ids == "9000527409"] = "CB0683", "right"
                type_index = {(k, s): np.flatnonzero((kind == k) & (side == s))
                              for k in TYPES for s in ("left", "right")}
            pos = {(r["seed"], r["arm"]): i for i, r in enumerate(rows)}
            for arm in arms:
                sel = [pos[(s, arm)] for s in seeds]
                for k in TYPES:
                    for s in ("left", "right"):
                        res[f"{arm}:{k}_{s}"] = float(counts[sel][:, type_index[(k, s)]].sum(1).mean())
        out[name] = res
        if base is None:
            base = res
        print(f"\n== {name}  n={res['n']} seeds {seeds[0]}-{seeds[-1]}  replicate identical: {res['replicate_identical']}")
        print(f"lean {m:+.2f} +/- {se:.2f} (SD {res['lean_sd']:.2f})")
        for arm in arms:
            print(f"  {arm:6s} DNa02 L/R {res[f'{arm}:DNa02_left']:.2f} / {res[f'{arm}:DNa02_right']:.2f}"
                  f"   receptors L/R {res[f'{arm}:receptor_left']:.0f} / {res[f'{arm}:receptor_right']:.0f}"
                  f"   DM1/VA2 relays L/R {res[f'{arm}:relay_DM1_VA2_left']:.0f} / {res[f'{arm}:relay_DM1_VA2_right']:.0f}"
                  f"   walk cells L/R {res[f'{arm}:walk_left']:.1f} / {res[f'{arm}:walk_right']:.1f}")
        if res is not base:
            d = base["lean"] - m
            wse = float(np.hypot(base["lean_se"], se))
            a = (m < base["lean"] / 3) and (m < 2 * se)
            b = res["total_both"] >= 0.5 * base["total_both"]
            c = (res["left:DNa02_left"] > res["left:DNa02_right"]) and (res["right:DNa02_right"] > res["right:DNa02_left"])
            relay_ok = res["relay_both"] >= 0.5 * base["relay_both"]
            verdict = ("REMOVES the lean" if a and b and c else
                       "reduces the lean" if d > 2 * wse else
                       "raises the lean" if -d > 2 * wse else "no effect shown")
            print(f"  vs baseline: fall {d:+.2f} (Welch SE {wse:.2f}); (a) {a} (b) {b} (c) {c}; "
                  f"relays >= 50% of baseline: {relay_ok} -> {verdict}")
        if any(f"both:{k}_left" in res for k in TYPES):
            print("  both-arm spikes L/R: " + ", ".join(
                f"{k} {res[f'both:{k}_left']:.0f}/{res[f'both:{k}_right']:.0f}" for k in TYPES))
            print("  one-sided own-side spikes L/R: " + ", ".join(
                f"{k} {res[f'left:{k}_left']:.0f}/{res[f'right:{k}_right']:.0f}" for k in TYPES
                if f"left:{k}_left" in res and f"right:{k}_right" in res))
    (root / f"summary-{names[0]}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
