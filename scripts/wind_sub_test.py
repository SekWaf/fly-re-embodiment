#!/usr/bin/env python3
"""Step 2 quick checks: does wind direction reach the navigation centre below the firing threshold?
(runs/wind-sub/PLAN.md)

Open loop, source brain (no antennal-lobe edits, as runs/nav-odorwind). Per seed: odor {off, on}
x wind {none, from 0, 45, ..., 315 deg relative to the body (+ = from the left)}, felt by
Johnston's organ zone C/E (senses.WindSense, 80 Hz as in the loop). Records, per left/right
group, the spike rate and the mean membrane depolarisation above rest (sub-threshold signal).

    uv run --frozen python scripts/wind_sub_test.py run --seed 400
    uv run --frozen python scripts/wind_sub_test.py judge
    uv run --frozen python scripts/wind_sub_test.py wiring
    uv run --frozen python scripts/wind_sub_test.py trace --seed 404   # exploratory, after judging
    uv run --frozen python scripts/wind_sub_test.py trace-report
"""

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import pandas as pd

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
ROOT = Path("runs/wind-sub")
ODOR_HZ = 100.0
WIND_HZ = 80.0
DIRS = tuple(range(0, 360, 45))
DURATION_S, SETTLE_S, CHUNK_S = 1.0, 0.2, 0.01
V_REST_MV = -52.0  # the model's resting potential (Shiu et al. 2024)
GROUPS = {
    "ER1": ["ER1"],
    "ER3a": ["ER3a_a,ER3a_d", "ER3a_b,ER3a_c"],
    "EPG": ["EPG"],
    "PFNa": ["PFNa"],
    "PFNp": ["PFNp"],
    "PFNm": ["PFNm"],
    "LNO": ["LNO1", "LNO2", "LNOa"],
    "FB5AB": ["FB5AB"],
    "hDeltaC": ["hDeltaC"],
    "hDeltaK": ["hDeltaK"],
    "PFL3": ["PFL3"],
    "PFL2": ["PFL2"],
    "DNa02": ["DNa02"],
    "DNa01": ["DNa01"],
}
# Measured preferred wind direction (deg, + = from the left) of each side's neurons:
# ring neurons R1/R3a are excited by contralateral wind (Okubo et al. 2020); ventral PFNs are
# tuned to 45 deg ipsilateral (Currier et al. 2020).
EXPECTED = {
    ("ER1", "left"): 270,
    ("ER1", "right"): 90,
    ("ER3a", "left"): 270,
    ("ER3a", "right"): 90,
    ("PFNa", "left"): 45,
    ("PFNa", "right"): 315,
}


def groups(table) -> dict:
    from fly_reembodiment.senses import jo_wind_ids

    ct = table.cell_type.fillna("")
    g = {}
    for name, types in GROUPS.items():
        for side in ("left", "right"):
            g[f"{name}_{side}"] = sorted(table.index[ct.isin(types) & (table.side == side)])
    jo = jo_wind_ids(table)
    for (zone, side), ids in jo.items():
        g[f"JO{zone}_{side}"] = sorted(ids)
    return g


def run(seed: int) -> None:
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain.fast import FastBrain
    from fly_reembodiment.senses import WindSense, jo_wind_ids

    table = al.load_annotations(DATASET)
    g = groups(table)
    circuit = json.loads(Path("configs/circuits/olfactory_vinegar6_v783.json").read_text("utf-8"))
    orn = list(circuit["input_ids"]["left"]) + list(circuit["input_ids"]["right"])
    wind = WindSense(jo_wind_ids(table), WIND_HZ)
    all_ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    brain = FastBrain(DATASET, all_ids, seed=seed)
    idx = {k: np.array([brain._index[x] for x in v], dtype=int) for k, v in g.items()}
    out = ROOT / f"seed{seed}"
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    for odor in (0, 1):
        for w in (None, *DIRS):
            brain.reset(seed=seed)
            stim = {}
            if odor:
                stim.update(dict.fromkeys(orn, ODOR_HZ))
            if w is not None:
                stim.update(wind.stimulus(math.radians(w), 0.0))
            t0 = time.perf_counter()
            v_sum = {k: 0.0 for k in idx}
            counts = {k: 0 for k in idx}
            n_avg = 0
            for k in range(round(DURATION_S / CHUNK_S)):
                brain.step(CHUNK_S, stim)
                if (k + 1) * CHUNK_S <= SETTLE_S + 1e-9:
                    continue
                v = brain.state_snapshot()["voltage_mV"]
                c = brain.last_all_counts
                for name, ix in idx.items():
                    v_sum[name] += float(v[ix].mean())
                    counts[name] += int(c[ix].sum())
                n_avg += 1
            window = n_avg * CHUNK_S
            row = {"seed": seed, "odor": odor, "wind": w, "wall_s": time.perf_counter() - t0}
            for name, ix in idx.items():
                row[f"{name}_dv_mV"] = v_sum[name] / n_avg - V_REST_MV
                row[f"{name}_hz"] = counts[name] / len(ix) / window
            rows.append(row)
            print(json.dumps({k: row[k] for k in ("seed", "odor", "wind", "wall_s")}), flush=True)
    (out / "rows.json").write_text(json.dumps(rows, indent=1), "utf-8")


def harmonic(values: dict) -> tuple[float, float]:
    """First-harmonic amplitude (same unit) and preferred direction (deg) over the 8 winds."""
    z = sum(values[d] * complex(math.cos(math.radians(d)), math.sin(math.radians(d))) for d in DIRS)
    z *= 2 / len(DIRS)
    return abs(z), math.degrees(math.atan2(z.imag, z.real)) % 360


def angle_diff(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def judge() -> dict:
    rows = []
    for f in sorted(ROOT.glob("seed*/rows.json")):
        rows += json.loads(f.read_text("utf-8"))
    seeds = sorted({r["seed"] for r in rows})
    names = sorted({k[: -len("_dv_mV")] for k in rows[0] if k.endswith("_dv_mV")})
    out = {"seeds": seeds, "tuning": {}, "rules": {}}
    for odor in (0, 1):
        for name in names:
            per = []
            for s in seeds:
                by = {r["wind"]: r for r in rows if r["seed"] == s and r["odor"] == odor}
                amp_v, pref_v = harmonic({d: by[d][f"{name}_dv_mV"] for d in DIRS})
                amp_r, pref_r = harmonic({d: by[d][f"{name}_hz"] for d in DIRS})
                per.append(
                    {
                        "seed": s,
                        "dv_none_mV": round(by[None][f"{name}_dv_mV"], 3),
                        "hz_none": round(by[None][f"{name}_hz"], 2),
                        "dv_tuning_mV": round(amp_v, 3),
                        "dv_pref_deg": round(pref_v),
                        "hz_tuning": round(amp_r, 2),
                        "hz_pref_deg": round(pref_r),
                        "hz_max": round(max(by[d][f"{name}_hz"] for d in DIRS), 2),
                    }
                )
            out["tuning"][f"odor{odor}/{name}"] = per
    # Pre-registered rule (PLAN.md): silence is the blocker for a wind-tuned group if, with odor
    # off, its sub-threshold tuning is >= 0.5 mV with the preferred direction within 90 deg of the
    # measured one in >= 3 of 4 seeds, while it fires < 1 Hz at every wind direction.
    for (grp, side), expected in EXPECTED.items():
        per = out["tuning"][f"odor0/{grp}_{side}"]
        ok = [
            p["dv_tuning_mV"] >= 0.5
            and angle_diff(p["dv_pref_deg"], expected) <= 90
            and p["hz_max"] < 1.0
            for p in per
        ]
        tuned = [
            p["dv_tuning_mV"] >= 0.5 and angle_diff(p["dv_pref_deg"], expected) <= 90 for p in per
        ]
        out["rules"][f"{grp}_{side}"] = {
            "expected_pref_deg": expected,
            "tuned_right_way_seeds": int(sum(tuned)),
            "silent_but_tuned_seeds": int(sum(ok)),
            "silence_is_blocker": bool(sum(ok) >= 3),
            "tuned_and_firing": bool(sum(tuned) >= 3 and not sum(ok) >= 3),
        }
    blocker = [k for k, v in out["rules"].items() if v["silence_is_blocker"]]
    out["silence_is_the_blocker_for"] = blocker
    # DNa02 tuning curve (left minus right, Hz) over the 8 directions, odor off / on
    for odor in (0, 1):
        curve = {}
        for d in DIRS:
            vals = [
                r["DNa02_left_hz"] - r["DNa02_right_hz"]
                for r in rows
                if r["odor"] == odor and r["wind"] == d
            ]
            curve[d] = round(float(np.mean(vals)), 2)
        out[f"dna02_left_minus_right_hz_odor{odor}"] = curve
    (ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "tuning"}, indent=1))
    return out


def wiring() -> dict:
    """Synapses per stage: for each group, the share of its input synapses that come from the
    previous stage's groups (direct), along the measured routes."""
    from fly_reembodiment.brain import antennal_lobe as al

    table = al.load_annotations(DATASET)
    rows = al.load_rows(DATASET)
    g = groups(table)
    ct = table.cell_type.fillna("")
    total_in = rows.groupby("post")["synapses"].sum()

    def share(pre_ids, post_ids) -> dict:
        pre_ids, post_ids = set(pre_ids), list(post_ids)
        sub = rows[rows.pre.isin(pre_ids) & rows.post.isin(post_ids)]
        direct = sub.groupby("post")["synapses"].sum().reindex(post_ids).fillna(0)
        exc = sub[sub.excitatory].groupby("post")["synapses"].sum().reindex(post_ids).fillna(0)
        tot = total_in.reindex(post_ids).fillna(0)
        frac = (direct / tot.replace(0, np.nan)).fillna(0)
        return {
            "synapses_per_neuron": round(float(direct.mean()), 1),
            "excitatory_pct": round(100 * float(exc.sum() / max(direct.sum(), 1)), 1),
            "share_of_input_pct": round(100 * float(frac.mean()), 2),
        }

    def ids(*types):
        return list(table.index[ct.isin(types)])

    jo = [x for k, v in g.items() if k.startswith("JO") for x in v]
    wed = list(table.index[ct.str.startswith("WED")])
    lal = list(table.index[ct.str.startswith("LAL")])
    stages = {
        "JO C/E -> WED (all WED types)": share(jo, wed),
        "WED -> LAL (all LAL types)": share(wed, lal),
        "WED -> ER1": share(wed, ids("ER1")),
        "WED -> ER3a": share(wed, ids("ER3a_a,ER3a_d", "ER3a_b,ER3a_c")),
        "LAL -> ER1": share(lal, ids("ER1")),
        "LAL -> ER3a": share(lal, ids("ER3a_a,ER3a_d", "ER3a_b,ER3a_c")),
        "ER1 -> EPG": share(ids("ER1"), ids("EPG")),
        "ER3a -> EPG": share(ids("ER3a_a,ER3a_d", "ER3a_b,ER3a_c"), ids("EPG")),
        "LAL -> LNO": share(lal, ids("LNO1", "LNO2", "LNOa")),
        "LNO -> PFNa": share(ids("LNO1", "LNO2", "LNOa"), ids("PFNa")),
        "PFNa -> hDeltaC": share(ids("PFNa"), ids("hDeltaC")),
        "FB5AB -> hDeltaC": share(ids("FB5AB"), ids("hDeltaC")),
        "hDeltaC -> PFL3": share(ids("hDeltaC"), ids("PFL3")),
        "EPG -> PFL3": share(ids("EPG"), ids("PFL3")),
        "PFL3 -> DNa02": share(ids("PFL3"), ids("DNa02")),
    }
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "wiring.json").write_text(json.dumps(stages, indent=1), "utf-8")
    print(json.dumps(stages, indent=1))
    return stages


def trace(seed: int) -> None:
    """Exploratory (after the judged test): every neuron's rate and depolarisation, odor off,
    wind none or from the 8 directions, to find where the direction signal is lost."""
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain.fast import FastBrain
    from fly_reembodiment.senses import WindSense, jo_wind_ids

    table = al.load_annotations(DATASET)
    wind = WindSense(jo_wind_ids(table), WIND_HZ)
    all_ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    brain = FastBrain(DATASET, all_ids, seed=seed)
    n = len(all_ids)
    winds = (None, *DIRS)
    hz = np.zeros((len(winds), n))
    dv = np.zeros((len(winds), n))
    for i, w in enumerate(winds):
        brain.reset(seed=seed)
        stim = {} if w is None else wind.stimulus(math.radians(w), 0.0)
        k_avg = 0
        for k in range(round(DURATION_S / CHUNK_S)):
            brain.step(CHUNK_S, stim)
            if (k + 1) * CHUNK_S <= SETTLE_S + 1e-9:
                continue
            dv[i] += brain.state_snapshot()["voltage_mV"] - V_REST_MV
            hz[i] += brain.last_all_counts
            k_avg += 1
        dv[i] /= k_avg
        hz[i] /= k_avg * CHUNK_S
        print(json.dumps({"seed": seed, "wind": w}), flush=True)
    order = [brain._index[x] for x in all_ids]
    out = ROOT / f"trace{seed}"
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out / "all.npz",
        ids=np.array(all_ids),
        hz=hz[:, order],
        dv=dv[:, order],
        winds=np.array([-1, *DIRS]),
    )


def trace_report() -> dict:
    """Where the wind-direction signal dies: neurons tuned to wind, by steps from the antenna."""
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.senses import jo_wind_ids

    f = max(ROOT.glob("trace*/all.npz"))
    d = np.load(f)
    ids = [str(x) for x in d["ids"]]
    hz, dv = d["hz"][1:], d["dv"][1:]  # the 8 directions
    ang = np.radians(np.array(DIRS))
    unit = np.cos(ang)[:, None] + 1j * np.sin(ang)[:, None]
    hz_tune = np.abs((hz * unit).sum(0)) * 2 / len(DIRS)
    dv_tune = np.abs((dv * unit).sum(0)) * 2 / len(DIRS)
    hz_max = hz.max(0)
    pos = {x: i for i, x in enumerate(ids)}
    table = al.load_annotations(DATASET)
    rows = al.load_rows(DATASET)
    rows = rows.assign(pre=rows.pre.astype(str), post=rows.post.astype(str))
    rows = rows[rows.synapses >= 5]
    jo = set().union(*map(set, jo_wind_ids(table).values()))
    # steps from the antenna's wind neurons (connections of >= 5 synapses)
    step = {x: 0 for x in jo}
    frontier = set(jo)
    by_pre = rows.groupby("pre")["post"].apply(list).to_dict()
    for k in range(1, 6):
        nxt = {q for p in frontier for q in by_pre.get(p, ()) if q not in step}
        for q in nxt:
            step[q] = k
        frontier = nxt
    ct = table.cell_type.fillna("?")
    report = {"file": str(f), "by_step": {}, "targets": {}}
    for k in range(6):
        ix = [pos[x] for x, s in step.items() if s == k and x in pos]
        if not ix:
            continue
        ix = np.array(ix)
        report["by_step"][k] = {
            "neurons": len(ix),
            "firing_over_1hz": int((hz_max[ix] > 1).sum()),
            "rate_tuned_over_2hz": int((hz_tune[ix] > 2).sum()),
            "dv_tuned_over_0.5mv": int((dv_tune[ix] > 0.5).sum()),
        }
    for name, types in {k: GROUPS[k] for k in ("ER1", "ER3a", "LNO", "PFNa", "EPG")}.items():
        members = [x for x in table.index[ct.isin(types)] if x in pos]
        report["targets"][name] = {
            "steps_from_antenna": sorted({step.get(x, -1) for x in members}),
            "max_rate_tuning_hz": round(float(hz_tune[[pos[x] for x in members]].max()), 3),
        }
    # Last tuned stage on the way to ER1: ER1's inputs and their inputs, with tuning
    er1 = set(table.index[ct.isin(GROUPS["ER1"])])
    up1 = rows[rows.post.isin(er1)].groupby("pre")["synapses"].sum()
    up2 = rows[rows.post.isin(set(up1.index))].groupby("pre")["synapses"].sum()

    def describe(series, top=12):
        out = []
        for pid, syn in series.sort_values(ascending=False).head(top).items():
            i = pos.get(pid)
            out.append(
                {
                    "type": ct.get(pid, "?"),
                    "synapses": int(syn),
                    "steps_from_antenna": step.get(pid, -1),
                    "hz_max": None if i is None else round(float(hz_max[i]), 2),
                    "hz_tuning": None if i is None else round(float(hz_tune[i]), 2),
                    "dv_tuning_mV": None if i is None else round(float(dv_tune[i]), 3),
                }
            )
        return out

    report["inputs_to_ER1"] = describe(up1)
    report["inputs_two_back_from_ER1"] = describe(up2)
    tuned = np.flatnonzero(hz_tune > 2)
    report["tuned_types_beyond_antenna"] = (
        pd.Series([ct.get(ids[i], "?") for i in tuned if ids[i] not in jo])
        .value_counts()
        .head(25)
        .to_dict()
    )
    (ROOT / "trace_report.json").write_text(json.dumps(report, indent=1), "utf-8")
    print(json.dumps(report, indent=1))
    return report


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--seed", type=int, required=True)
    sub.add_parser("judge")
    sub.add_parser("wiring")
    t = sub.add_parser("trace")
    t.add_argument("--seed", type=int, required=True)
    sub.add_parser("trace-report")
    a = p.parse_args()
    {
        "run": lambda: run(a.seed),
        "judge": judge,
        "wiring": wiring,
        "trace": lambda: trace(a.seed),
        "trace-report": trace_report,
    }[a.cmd]()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
