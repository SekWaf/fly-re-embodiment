#!/usr/bin/env python3
"""Held-still entry-weight test (docs/tracks/walkmode-entry-PLAN.md). Diagnostic only, never a model default.
Same brain, settings and seeds as walkmode-mirror (mirrored right antenna, [PROPOSED] option, D-FLY-6 unanswered):
walking mode on (177 Hz x 2 mV on both DNa02), smell 0.044, gain 15 Hz per JO cell, BOTH antennae scaled C x 22/46,
E x 110/157, 4 s, seeds 157-162 (worker 1) / 163-168 (worker 2).
Weight sets (applied after every trial reset; the start state is restored with the set-up weights first):
  as_is   - unchanged (its off / E_left / E_right arms must reproduce walkmode-mirror exactly);
  boost_R - every synapse from right AMMC012 onto left PS234 and onto left PS261 scaled so each crossing total equals the
            left -> right total (AMMC012_L -> PS234_R, AMMC012_L -> PS261_R);
  cut_L   - the mirror control: left AMMC012 -> right PS234 / PS261 scaled down to the right -> left totals.
Arms per seed: {off, E_left, E_right} x {as_is, boost_R, cut_L} = 9, plus mirrored E_right at 1.4x and 2x input
(as_is) = 11."""
import argparse
import copy
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.append(str(Path.cwd() / "scripts"))
import walkmode_mirror_run as MR  # noqa: E402
import walkmode_run as WM  # noqa: E402
import wind_still_run as W  # noqa: E402

DRIVE_HZ, ODOR = MR.DRIVE_HZ, MR.ODOR
SHARDS = MR.SHARDS
WINDS = {"off": (), "E_left": ("E_left",), "E_right": ("E_right",)}
SETS = ("as_is", "boost_R", "cut_L")
ARMS = {f"{w}|{s}": g for s in SETS for w, g in WINDS.items()}
ARMS |= {"E_right_x1.4|as_is": ("E_right",), "E_right_x2|as_is": ("E_right",)}
MULT = {"E_right_x1.4|as_is": 1.4, "E_right_x2|as_is": 2.0}
TARGETS = ("PS234", "PS261")


def crossing_rows(brain, config):
    """Edge rows (indices into brain._w) per (sender side, target type): AMMC012 on one side -> TARGET on the other."""
    import numpy as np
    from fly_reembodiment.brain import malecns

    t = malecns.annotations(Path(config["dataset_path"]))
    t.index = t.index.astype(str)
    sd = dict(zip(t.index, malecns._side(t)))
    ty = t["type"].fillna("").astype(str).to_dict()
    ids = [str(c) for c in brain.neuron_ids]
    kind = np.array([ty.get(c, "") for c in ids])
    side = np.array([sd.get(c, "") for c in ids])
    pre, post = brain._pre, brain._post
    out = {}
    for s, o in (("L", "R"), ("R", "L")):
        src = (kind == "AMMC012") & (side == s)
        for T in TARGETS:
            dst = (kind == T) & (side == o)
            rows = np.flatnonzero(src[pre] & dst[post])
            out[(s, T)] = rows
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker", type=int, choices=(1, 2), required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--smoke", action="store_true")
    a = p.parse_args()
    os.environ.setdefault("FLY_BRAIN_MAX_CONCURRENT", "2")
    import numpy as np
    from arena_replay import set_priority
    from fly_reembodiment.slots import acquire_brain_slot

    set_priority()
    acquire_brain_slot("walkmode-entry")
    print("brain slot ready", flush=True)
    config, brain, parts, smell, wind, walk = MR.build_mirror()
    steering = parts.steering
    index = {c: i for i, c in enumerate(brain.neuron_ids)}
    jo = {f"{z}_{s}": ids for (z, s), ids in wind.encoder.ids.items()}
    groups = {f"{n}_{s}": [index[c] for c in steering.ids[n][s]] for n in ("DNa01", "DNa02") for s in W.SIDES}
    groups |= {k: [index[c] for c in v] for k, v in jo.items()}
    state, dynamics = brain.get_state(), copy.deepcopy(smell.dynamics)
    w_start = brain._w.copy()  # weights at set-up (set-up may change some after construction)
    rates = {arm: {c: r * MULT.get(arm, 1.0) for c, r in MR.group_rates(wind, g).items()} for arm, g in ARMS.items()}
    rows_x = crossing_rows(brain, config)
    w0 = w_start
    total = {k: float(w0[v].sum()) for k, v in rows_x.items()}
    print("crossing totals (mV-scaled):", {f"{s}->{T}": round(v, 3) for (s, T), v in total.items()},
          "rows:", {f"{s}->{T}": len(v) for (s, T), v in rows_x.items()}, flush=True)
    if any(len(v) == 0 or total[k] <= 0 for k, v in rows_x.items()):
        raise ValueError("a crossing link is missing or not excitatory")
    factors = {"as_is": {}, "boost_R": {}, "cut_L": {}}
    for T in TARGETS:
        factors["boost_R"][("R", T)] = total[("L", T)] / total[("R", T)]
        factors["cut_L"][("L", T)] = total[("R", T)] / total[("L", T)]
    print("factors:", {k: {f"{s}->{T}": round(f, 4) for (s, T), f in v.items()} for k, v in factors.items()}, flush=True)

    import still_fly_smell_sides as SF
    base_reset = SF.reset_trial
    current = {"set": "as_is"}

    def reset_with_weights(brain_, state_, smell_, dynamics_, seed_):
        brain_._w = w_start.copy()             # set-up weights so set_state's hash check passes
        brain_._sync_weights()
        base_reset(brain_, state_, smell_, dynamics_, seed_)
        f = factors[current["set"]]
        if f:
            for k, fac in f.items():
                brain_._w[rows_x[k]] *= fac
            brain_._sync_weights()

    SF.reset_trial = reset_with_weights
    if a.smoke:
        WM.STEPS = 10
    a.output.mkdir(parents=True, exist_ok=False)
    names = ["E_right|as_is", "E_right|boost_R"] if a.smoke else list(ARMS)
    seeds = SHARDS[a.worker][:1] if a.smoke else SHARDS[a.worker]
    rows, all_counts, applied = [], [], {}
    for seed in seeds:
        for arm in names:
            current["set"] = arm.split("|")[1]
            c, yaw, sp = WM.trial(brain, smell, steering, state, dynamics, seed, ODOR, rates[arm], walk.ids, DRIVE_HZ, groups)
            applied.setdefault(current["set"], []).append({f"{s}->{T}": float(brain._w[r].sum()) for (s, T), r in rows_x.items()})
            rows.append({"seed": seed, "arm": arm, "yaw_deg_s": yaw, "spikes": sp})
            all_counts.append(c.astype(np.int32))
            print(json.dumps({k: v for k, v in rows[-1].items() if k != "spikes"}), flush=True)
    ref = names.index("E_right|boost_R") if not a.smoke else 1
    current["set"] = names[ref].split("|")[1]
    rep = WM.trial(brain, smell, steering, state, dynamics, seeds[0], ODOR, rates[names[ref]], walk.ids, DRIVE_HZ, groups)
    identical = bool(np.array_equal(rep[0], all_counts[ref]) and rep[1] == rows[ref]["yaw_deg_s"])
    print("replicate identical:", identical, flush=True)
    print("applied crossing totals:", json.dumps(applied), flush=True)
    np.savez_compressed(a.output / "all_counts.npz", counts=np.asarray(all_counts),
                        neuron_ids=np.asarray(brain.neuron_ids, dtype=str))
    (a.output / "trials.json").write_text(json.dumps({
        "drive_hz": DRIVE_HZ, "odor": ODOR, "gain": MR.GAIN, "steps": WM.STEPS, "dt_s": WM.DT,
        "replicate_identical": identical, "scale": MR.SCALE,
        "mirror_antenna_wind": brain.metadata["provenance"]["mirror_antenna_wind"],
        "crossing_totals": {f"{s}->{T}": v for (s, T), v in total.items()},
        "crossing_rows": {f"{s}->{T}": len(v) for (s, T), v in rows_x.items()},
        "factors": {k: {f"{s}->{T}": f for (s, T), f in v.items()} for k, v in factors.items()},
        "applied_totals": applied,
        "manifest_sha256": hashlib.sha256(W.MANIFEST.read_bytes()).hexdigest(),
        "weights_sha256": state["weights_sha256"],
        "input_hz_sum": {arm: {k: float(sum(rates[arm].get(c, 0) for c in v)) for k, v in jo.items()} for arm in ARMS},
        "rows": rows}, indent=1))
    return int(not identical)


if __name__ == "__main__":
    raise SystemExit(main())
