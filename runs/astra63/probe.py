"""Direct receptors, replayed leg frames, dynamic bilateral vinegar, matched cuts."""

from runtime import HERE, build, exclusive

# isort: split
import argparse
import json
import math

import numpy as np
from fleet import Batch
from focus import groups, leg_replay
from rapid import state

from fly_reembodiment.orn import OrnDynamics


def assay(
    m,
    p,
    name,
    angles,
    windows=80,
    level=0.1,
    legs=True,
    *,
    novel=False,
    pulse=False,
    replay=None,
    fixed=0.135,
    strong=0.70,
    weak=0.35,
):
    # Frame j=0 begins after clean equilibration. A common raw concentration
    # eliminates antenna differences. Constant .16 is a receptor-level control.
    source = replay or ("active-24209-left" if novel else "active-24208-ahead")
    frames = leg_replay(p, source) if legs else None
    trials = [(a, stim) for a in angles for stim in ("air", "dynamic", "static")]
    standard = len(trials)
    if novel:
        trials.extend(
            [(None, k) for k in ["left", "right", "equal", "footL", "footR", "oral", "both"]]
        )
    batch = Batch(m, p, len(trials))
    batch.step([p.frame()] * len(trials), 80)
    ids = groups(p)
    # probe additional pathway groups (type averages on each side)
    for typ in [
        "SAD008",
        "DNge123",
        "AN03A008",
        "DNa03",
        "SAD085",
        "AN06B009",
        "GNG661",
        "DNge084",
        "PS059",
        "FB5AB",
        "hDeltaC",
        "hDeltaK",
        "MDN",
        "PFNp_b",
    ]:
        for s in ["left", "right"]:
            idx = np.flatnonzero((p.typ == typ) & (p.side == s))
            if idx.size:
                ids[typ, s] = idx
    dyn = OrnDynamics(np.ones(1))
    trace = []
    for j in range(windows):
        leg = dict(zip(p.mech_pos, frames[j + 50])) if legs else {}
        exposure = 0.0 if pulse and j >= 40 else level
        levels = {
            "air": 0.0,
            "dynamic": float(dyn.step(exposure, 0.02)[0]),
            "static": fixed if novel else 0.16,
        }
        X = [
            p.frame((levels[stim],) * 2, None if a is None else math.radians(a), leg_hz=leg)
            for a, stim in trials[:standard]
        ]
        if novel:
            X.extend(
                p.frame(pair, leg_hz=leg)
                for pair in [(strong, weak), (weak, strong), ((strong + weak) * 0.5,) * 2]
            )
            for feet, wet in [(("lf",), False), (("rf",), False), ((), True), (("lf", "rf"), True)]:
                X.append(p.frame((fixed, fixed), feet=feet, mouth=wet, leg_hz=leg))
        returned = batch.step(X)
        R = np.stack([r for r, _ in returned], 1)
        inputs = {k: [c[k] for _, c in returned] for k in returned[0][1]}
        hz = {g + "_" + s: R[i].mean(0) for (g, s), i in ids.items()}

        def d(g, hz=hz):
            return hz[g + "_left"] - hz[g + "_right"]

        hz["yaw"] = 4 * d("DNa02") + d("DNa01")
        hz["speed"] = (
            np.mean([hz[g + "_" + s] for g in ("DNg97", "DNg100") for s in ("left", "right")], 0)
            * 7
            / 6.296875
        )
        hz["ext"] = R[p.positions(p.circuit["proboscis_motor_ids"])].sum(0)
        hz["pump"] = R[p.positions(p.circuit["pump_motor_ids"])].sum(0)
        hz["saturated"] = (R >= 199.0).sum(0)
        trace.append({"level": levels["dynamic"], "counts": inputs, "hz": hz})
    summary = []
    for start in range(0, windows, 20):
        arr = trace[start : start + 20]
        hz = {k: np.mean([v["hz"][k] for v in arr], axis=0).round(5).tolist() for k in arr[0]["hz"]}
        counts = {
            k: np.sum([v["counts"][k] for v in arr], axis=0).round(5).tolist()
            for k in arr[0]["counts"]
        }
        summary.append(
            {
                "start": start,
                "hz": hz,
                "counts": counts,
                "level": np.mean([v["level"] for v in arr]),
            }
        )
        print(
            name,
            start,
            round(summary[-1]["level"], 3),
            "yaw columns air,dyn,static per angle",
            np.round(hz["yaw"], 1),
            flush=True,
        )
    return {
        "name": name,
        "trials": trials,
        "legs": legs,
        "raw": level,
        "pulse": pulse,
        "summary": summary,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name", nargs="+")
    ap.add_argument(
        "--angles", nargs="+", type=int, default=[60, -60, 120, -120, 40, -40, 75, -75, 140, -140]
    )
    ap.add_argument("--windows", type=int, default=80)
    ap.add_argument("--no-legs", action="store_true")
    ap.add_argument("--pulse", action="store_true")
    args = ap.parse_args()
    m, p = exclusive(build)("cuda", 15.0, compact=True)
    for name in args.name:
        m.load_state_dict(state(name))
        data = assay(
            m, p, name, [None] + args.angles, args.windows, legs=not args.no_legs, pulse=args.pulse
        )
        (
            HERE
            / (
                name
                + (".still" if args.no_legs else "")
                + (".pulse" if args.pulse else "")
                + ".probe.json"
            )
        ).write_text(json.dumps(data, allow_nan=False))
