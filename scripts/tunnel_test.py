#!/usr/bin/env python3
"""Wind-tunnel scorecard after Álvarez-Salvado et al. 2018 (runs/tunnel; plan in PLAN.md).

Steady wind (11.9 cm/s) and one 10 s odor pulse everywhere (plume.WindTunnel); 35 s trials:
odor from 10 to 20 s. Walkers: the published walking model (the authors' code and fitted
parameters, a stand-in for real flies), the same model with its odor input set to 0 (random
walker), and the brain fly. Measures as in the paper (definitions from its Methods, read as a
summary: UNVERIFIED in detail), in windows relative to odor onset: before (-10..0 s; the paper
used -30..0), during (2..3 s), after (11..13 s): ground speed (frames under 1 mm/s left out),
upwind velocity, and turn probability (curvature = angular speed / ground speed above
20 deg/mm).

    uv run --frozen python scripts/tunnel_test.py point            # the model without a body
    uv run --frozen python scripts/tunnel_test.py jobs > runs/tunnel/jobs.txt
    uv run --frozen python scripts/tunnel_test.py run --walker model --seed 900
    uv run --frozen python scripts/tunnel_test.py summary
    uv run --frozen python scripts/tunnel_test.py --study saccade jobs   # second study
"""

import argparse
import json
import math
import sys
import tomllib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
ROOT = Path("runs/tunnel")
POINT = Path("runs/tunnel/point.json")
DT = 0.02
ON_S, PULSE_S, DURATION_S = 10.0, 10.0, 35.0
WINDOWS = {"before": (-10.0, 0.0), "during": (2.0, 3.0), "after": (11.0, 13.0)}
WALKERS = (
    "model",
    "random",
    "brain",
    "braincx",
    "brainmeas",
    "braincxs",
    "brainfed",
    "brainhungry",
    "braincxa",
    "braincxm",
    "braincxsac",
    "braincxpiv",
)
SEEDS = {"model": range(900, 916), "random": range(900, 916), "brain": range(900, 908)}
TRANSLATOR = "proportional"
# First study: the first hand-made turn rule. Second (runs/tunnel-saccade/PLAN.md): the
# saccade rule, on new seeds; the brain does not use this rule, so no brain runs.
STUDIES = {
    "tunnel": ("runs/tunnel", "proportional", SEEDS),
    "saccade": (
        "runs/tunnel-saccade",
        "saccade",
        {"model": range(916, 932), "random": range(916, 932)},
    ),
    # Third (runs/tunnel-cx/PLAN.md): the brain fly with the separate compass model (cx_model)
    # and the measured steering mapping, against the same brain fly without the compass model.
    "cx": (
        "runs/tunnel-cx",
        "proportional",
        {"braincx": range(960, 968), "brainmeas": range(960, 968)},
    ),
    # Fourth (runs/tunnel-cxs/PLAN.md): as braincx plus the owner-approved lost-smell search
    # stand-in (cx_model.search_standin); same seeds as runs/tunnel-cx.
    "cxsearch": ("runs/tunnel-cxs", "proportional", {"braincxs": range(960, 968)}),
    # Fifth (runs/tunnel-hunger/PLAN.md): weak odor; brain fly with the compass model, fed or
    # 12 h without food (hunger.py measured release gains).
    "hunger": (
        "runs/tunnel-hunger",
        "proportional",
        {"brainfed": range(970, 978), "brainhungry": range(970, 978)},
    ),
    # Sixth (runs/tunnel-cxa/PLAN.md): the search stand-in with its turns adding up to one
    # target heading, as in the published model (cx_model search_mode "accumulate"); new seeds.
    "cxacc": ("runs/tunnel-cxa", "proportional", {"braincxa": range(1010, 1018)}),
    # Seventh (runs/tunnel-cxm/PLAN.md): as braincxa with the measured smell input of step 4
    # (scripts/odor_dn_trace.py MEASURED), which gave the real one-antenna DNa02 see-saw.
    "cxmeasured": ("runs/tunnel-cxm", "proportional", {"braincxm": range(1020, 1028)}),
    # Eighth (runs/tunnel-cxsac/PLAN.md): as braincxa, but the search stand-in turns the body
    # with the published-model walker's saccade rule (cx_model search_mode "saccade").
    "cxsaccade": ("runs/tunnel-cxsac", "proportional", {"braincxsac": range(1040, 1048)}),
    # Ninth (runs/tunnel-cxpiv/PLAN.md): as braincxsac, but the saccade's drive pair is taken
    # relative to the fly's normal walking drive (pivot: outer at walking pace, inner stopped).
    "cxpivot": ("runs/tunnel-cxpiv", "proportional", {"braincxpiv": range(1050, 1058)}),
}
LOW_LEVEL = 0.05  # weak odor for the hunger study (hand-set; ORNs about 30 Hz instead of 125)
BASE_DRIVE = 0.43  # the model's 6 mm/s baseline (authors' fit) at ~14 mm/s per unit drive
FAR_MM = 5000.0  # a food this far upwind is never reached: it only sets the wind direction


def wind_angle(seed: int) -> float:
    """The fly always starts facing +x; the wind comes from a random direction instead."""
    return float(np.random.default_rng(seed).uniform(-math.pi, math.pi))


def config(walker: str, seed: int) -> dict:
    if walker.startswith("brain"):
        from feed_closed_test import config as brain_config

        c = brain_config("none", seed)
        for key in ("eating_rule", "tastant"):
            c.pop(key, None)
        c.update(wind_sense_hz=80.0, base_drive=BASE_DRIVE)
        if walker in (
            "braincx",
            "brainmeas",
            "braincxs",
            "brainfed",
            "brainhungry",
            "braincxa",
            "braincxm",
            "braincxsac",
            "braincxpiv",
        ):
            c.update(motor_mapping="measured")  # measured steering mapping (step 3)
        if walker in ("brainfed", "brainhungry"):
            c.update(
                extra_parts=["fly_reembodiment.cx_model:factory"],
                cx_model={},
                tunnel_level=LOW_LEVEL,
            )
        if walker == "brainhungry":
            c.update(hunger_hours=12.0)
        if walker == "braincx":
            c.update(extra_parts=["fly_reembodiment.cx_model:factory"], cx_model={})
        if walker == "braincxs":
            c.update(
                extra_parts=["fly_reembodiment.cx_model:factory"],
                cx_model={"search_standin": True},
            )
        if walker == "braincxm":
            from odor_dn_trace import MEASURED

            c.update(MEASURED)
        if walker == "braincxsac":
            c.update(
                extra_parts=["fly_reembodiment.cx_model:factory"],
                cx_model={"search_standin": True, "search_mode": "saccade"},
            )
        if walker == "braincxpiv":
            c.update(
                extra_parts=["fly_reembodiment.cx_model:factory"],
                cx_model={"search_standin": True, "search_mode": "pivot"},
            )
        if walker in ("braincxa", "braincxm"):
            c.update(
                extra_parts=["fly_reembodiment.cx_model:factory"],
                cx_model={"search_standin": True, "search_mode": "accumulate"},
            )
    else:
        c = tomllib.loads(Path("configs/food.toml").read_text(encoding="utf-8"))
        c.update(wind_base_drive=BASE_DRIVE, seed=seed, wind_translator=TRANSLATOR)
    a = wind_angle(seed)
    c.update(
        seed=seed,
        video=False,
        navigation="tunnel",
        tunnel_walker="brain" if walker.startswith("brain") else walker,
        tunnel_on_s=ON_S,
        tunnel_pulse_s=PULSE_S,
        max_duration_s=DURATION_S,
        foods_mm=[[FAR_MM * math.cos(a), FAR_MM * math.sin(a)]],
    )
    return c


def measures(t, xy, yaw, upwind_rad):
    """Per-window means of the paper's three measures for one trial."""
    t, xy, yaw = np.asarray(t), np.asarray(xy, float), np.unwrap(np.asarray(yaw, float))
    v = np.diff(xy, axis=0) / DT
    speed = np.hypot(v[:, 0], v[:, 1])
    up = v @ np.array([math.cos(upwind_rad), math.sin(upwind_rad)])
    ang = np.degrees(np.abs(np.diff(yaw))) / DT
    tm = t[1:] - ON_S
    out = {}
    for name, (a, b) in WINDOWS.items():
        w = (tm >= a) & (tm < b)
        moving = w & (speed >= 1.0)
        curv = ang[moving] / speed[moving]
        out[name] = {
            "speed": float(speed[moving].mean()) if moving.any() else 0.0,
            "upwind": float(up[w].mean()),
            "turn_p": float((curv > 20.0).mean()) if moving.any() else 0.0,
        }
    return out


def point(n: int = 500) -> dict:
    """The published model on a point fly (no body): what the yardstick should look like."""
    from fly_reembodiment.plume import WindNavigator, WindTunnel

    res = {}
    for walker in ("model", "random"):
        trials = []
        for seed in range(n):
            a = wind_angle(10_000 + seed)
            tunnel = WindTunnel(a + math.pi, on_s=ON_S, pulse_s=PULSE_S)
            nav = WindNavigator(tunnel.upwind_rad, seed=seed)
            h = 0.0
            xy, ts, hs = [(0.0, 0.0)], [0.0], [0.0]
            for k in range(round(DURATION_S / DT)):
                odor = tunnel.concentration(None) if walker == "model" else 0.0
                h += math.radians(nav.sample(odor, h))
                x, y = xy[-1]
                xy.append(
                    (x + nav.speed_mm_s * DT * math.cos(h), y + nav.speed_mm_s * DT * math.sin(h))
                )
                tunnel.step(DT)
                ts.append((k + 1) * DT)
                hs.append(h)
            trials.append(measures(ts, xy, hs, tunnel.upwind_rad))
        res[walker] = pooled(trials)
    ROOT.mkdir(parents=True, exist_ok=True)
    POINT.write_text(json.dumps(res, indent=1), "utf-8")
    print(json.dumps(res, indent=1))
    return res


def pooled(trials: list) -> dict:
    return {
        w: {
            m: round(float(np.mean([t[w][m] for t in trials])), 3)
            for m in ("speed", "upwind", "turn_p")
        }
        for w in WINDOWS
    } | {"n": len(trials)}


def run(walker: str, seed: int) -> None:
    from fly_reembodiment import foraging

    out = ROOT / f"{walker}{seed}"
    foraging.run_food_seeking(config(walker, seed), out, DATASET)
    print(walker, seed, "done", flush=True)


def trial_measures(folder: Path) -> dict:
    rows = [json.loads(x) for x in (folder / "trace.jsonl").open()]
    c = json.loads((folder / "manifest.json").read_text("utf-8")).get("config", {})
    a = math.atan2(c["foods_mm"][0][1], c["foods_mm"][0][0]) if c else None
    t = [0.0] + [r["input_time_s"] + DT for r in rows]
    first = rows[0]
    xy = [first["position_mm"][:2]] + [r["position_mm"][:2] for r in rows]
    yaw = [first["yaw_rad"]] + [r["yaw_rad"] for r in rows]
    return measures(t, xy, yaw, a)


def summary() -> dict:
    out = {"point": json.loads(POINT.read_text("utf-8")), "translator": TRANSLATOR}
    per = {}
    walkers = [w for w in WALKERS if w in SEEDS]
    for walker in walkers:
        trials = [trial_measures(ROOT / f"{walker}{s}") for s in SEEDS[walker]]
        per[walker] = trials
        out[walker] = pooled(trials)
    rules = {}
    for walker in walkers:
        p, tr = out[walker], per[walker]
        rules[walker] = {
            "upwind_up_in_odor": p["during"]["upwind"] > p["before"]["upwind"],
            "upwind_up_trials": sum(t["during"]["upwind"] > t["before"]["upwind"] for t in tr),
            "faster_in_odor": p["during"]["speed"] > p["before"]["speed"],
            "more_turns_after": p["after"]["turn_p"] > p["during"]["turn_p"],
            "slower_after": p["after"]["speed"] < p["during"]["speed"],
            "n": len(tr),
        }
    out["rules"] = rules
    if "brainhungry" in rules:
        h, f = out["brainhungry"], out["brainfed"]
        rise_h = h["during"]["upwind"] - h["before"]["upwind"]
        rise_f = f["during"]["upwind"] - f["before"]["upwind"]
        out["upwind_rise"] = {"hungry": round(rise_h, 3), "fed": round(rise_f, 3)}
        out["hunger_met"] = bool(
            rise_h > rise_f
            and rules["brainhungry"]["upwind_up_trials"] > rules["brainfed"]["upwind_up_trials"]
        )
        (ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
        print(json.dumps(out, indent=1))
        return out
    if "braincxm" in rules:
        a = rules["braincxm"]
        out["yardstick_met"] = bool(
            a["upwind_up_in_odor"]
            and a["upwind_up_trials"] >= 6
            and a["faster_in_odor"]
            and a["more_turns_after"]
            and a["slower_after"]
        )
        (ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
        print(json.dumps(out, indent=1))
        return out
    search = next(
        (w for w in ("braincxs", "braincxa", "braincxsac", "braincxpiv") if w in rules), None
    )
    if search:
        a = rules[search]
        out["search_met"] = bool(
            a["more_turns_after"]
            and a["slower_after"]
            and a["upwind_up_in_odor"]
            and a["upwind_up_trials"] >= 6
        )
        out["search_brain_like_model"] = bool(out["search_met"] and a["faster_in_odor"])
        ref = Path("runs/tunnel-cx/summary.json")
        if ref.exists():
            out["braincx_reference"] = json.loads(ref.read_text("utf-8")).get("braincx")
        (ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
        print(json.dumps(out, indent=1))
        return out
    if "braincx" in rules:
        a, b = rules["braincx"], rules["brainmeas"]
        out["cx_met"] = bool(
            a["upwind_up_in_odor"]
            and a["upwind_up_trials"] >= 6
            and out["braincx"]["during"]["upwind"] > out["brainmeas"]["during"]["upwind"]
        )
        out["cx_brain_like_model"] = bool(
            a["upwind_up_in_odor"]
            and a["faster_in_odor"]
            and a["more_turns_after"]
            and a["slower_after"]
            and a["upwind_up_trials"] >= 6
        )
        out["control_upwind_up_trials"] = b["upwind_up_trials"]
        (ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
        print(json.dumps(out, indent=1))
        return out
    m, r = rules["model"], rules["random"]
    out["yardstick_met"] = bool(
        m["upwind_up_in_odor"]
        and m["faster_in_odor"]
        and m["more_turns_after"]
        and m["slower_after"]
        and m["upwind_up_trials"] >= 12
        and out["model"]["during"]["upwind"] > out["random"]["during"]["upwind"]
        and r["upwind_up_trials"] < 12
    )
    b = rules.get("brain")
    out["brain_like_model"] = b is not None and bool(
        b["upwind_up_in_odor"]
        and b["faster_in_odor"]
        and b["more_turns_after"]
        and b["slower_after"]
        and b["upwind_up_trials"] >= 6
    )
    (ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps({k: v for k, v in out.items()}, indent=1))
    return out


def jobs() -> None:
    study = next(k for k, v in STUDIES.items() if v[0] == str(ROOT).replace("\\", "/"))
    for walker in WALKERS:
        for s in SEEDS.get(walker, ()):
            print(
                f"{walker}{s}|uv run --frozen python scripts/tunnel_test.py --study {study} "
                f"run --walker {walker} --seed {s}"
            )


def main() -> int:
    global ROOT, TRANSLATOR, SEEDS
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--study", choices=STUDIES, default="tunnel")
    sub = parser.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--walker", choices=WALKERS, required=True)
    r.add_argument("--seed", type=int, required=True)
    sub.add_parser("point")
    sub.add_parser("jobs")
    sub.add_parser("summary")
    args = parser.parse_args()
    root, TRANSLATOR, SEEDS = STUDIES[args.study]
    ROOT = Path(root)
    {"run": lambda: run(args.walker, args.seed), "point": point, "jobs": jobs, "summary": summary}[
        args.cmd
    ]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
