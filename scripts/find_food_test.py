#!/usr/bin/env python3
"""Whole test (research doc step 8): does the brain fly find and eat food in the odor plume?
(runs/find-food/PLAN.md)

Scene: configs/food_brain.toml foods (sugar patches 8-21 mm away, odor puffs carried by the
wind), 30 s, the loop brain of scripts/feed_closed_test.py (sugar). Arms:
- default: the loop as it is (hand-made steering readout);
- full: plus the measured steering mapping, the separate compass model and the owner-approved
  lost-smell search stand-in (cx_model), with the antennae's wind sense on.

    uv run --frozen python scripts/find_food_test.py run --arm full --seed 990
    uv run --frozen python scripts/find_food_test.py summary
"""

import argparse
import json
import math
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
ROOT = Path("runs/find-food")
ARMS = (
    "default",
    "full",
    "full2",
    "full3",
    "full4",
    "full5",
    "full6",
    "full7",
    "full8",
    "full9",
    "full10",
    "blind10",
    "same10",
    "real11",
    "real12",
    "real13",
    "real14",
    "real15",
    "diag_big",
    "diag_odorcap",
)
SEEDS = range(990, 998)
REAL_CONFIRM_ARMS = ("real15", "blind15")
# Study -> (folder, seeds). "debug": the seeds every arm so far was tuned and judged on;
# "confirm": fresh seeds for confirming a candidate (pre-registered in its folder's PLAN.md);
# there every arm also records which feet stand on the food (recorded only, changes nothing).
STUDIES = {
    "debug": (Path("runs/find-food"), range(990, 998)),
    "confirm": (Path("runs/find-food-confirm"), range(1300, 1308)),
    # diagnostics only (find-food-diag/PLAN.md), on the confirm seeds, paired with full8 there
    "diag": (Path("runs/find-food-diag"), range(1300, 1308)),
    # find-food-confirm2/PLAN.md: new fresh seeds, 16 of them; every arm with sugar patches the
    # real assay's size (radius 1.5 mm, Corrales-Carvajal et al. 2016)
    "confirm2": (Path("runs/find-food-confirm2"), range(1400, 1416)),
    # find-food-control2/PLAN.md: full10 without smell, and without left/right smell difference,
    # on the confirm2 seeds and scene, judged against full10 there
    "control2": (Path("runs/find-food-control2"), range(1400, 1416)),
    # find-food-turned/PLAN.md: the same scene turned about the start so the first sugar lies
    # 90 deg to the fly's left (even seeds) or right (odd seeds), not nearly straight ahead
    "turned": (Path("runs/find-food-turned"), range(1500, 1516)),
    "turned-dry": (Path("runs/find-food-turned-dry"), range(1490, 1492)),
    # find-food-real-short/PLAN.md: meals need the labellum tip on the sugar (no head-centre
    # reach rule); short test on 8 already used seeds (confirm2's first 8)
    "real-short": (Path("runs/find-food-real-short"), range(1400, 1408)),
    "real-short2": (Path("runs/find-food-real-short2"), range(1400, 1408)),
    "real-short3": (Path("runs/find-food-real-short3"), range(1400, 1408)),
    "real-confirm": (Path("runs/find-food-real-confirm"), range(1600, 1616)),
}
STUDY = "debug"


def use_study(name: str) -> None:
    global STUDY, ROOT, SEEDS
    STUDY = name
    ROOT, SEEDS = STUDIES[name]


DURATION_S = 30.0
# PLAN-6.md: read by eye from Thoma et al. 2016 Fig 6i (3.0 vs 9.9 mm/s on sugar vs water); in
# this body a leg drive of 0.164 gives 0.30 of the 0.43 walking speed. CORRECTION (2026-11-29):
# the on-sugar value is most likely tracking noise (frame-to-frame error at an unstated frame rate,
# docs/tracks/sugar-stop-search-lit.md); real flies on sugar most likely stand nearly still, so
# this is not a measured setting.
MEASURED_BRAKE = {"factor": 0.38, "hold_s": 0.5}
# Real flies' stops next to sugar with the head just out of reach (Corrales-Carvajal 2016 tracks,
# scripts/real_stop_outside_reach.py, docs/tracks/real-stop-outside-reach.md): stops >= 1 s,
# median 2.84 s, quartiles 1.62-5.8 s, fitted log-normal sigma (ln 5.8 - ln 1.62) / 1.349 = 0.95.
REAL_STOP_S = {"median": 2.84, "sigma": 0.95, "min": 1.0}
REAL = ("real11", "real12", "real13", "real14", "real15")
# Owner decision 2026-11-30 (A): a fly stopped on sugar lowers its body. Every tibia flexed by
# 0.15 rad: head centre 1.08 -> 0.91 mm standing (a feeding fly side-on, McKellar et al. 2020 Fig
# 2A: about 0.85-0.9 mm, rough), and the fully extended mouth then reaches the floor (tip point
# 0.005-0.015 mm up). Ramp time constant 0.15 s hand-set.
LOWER_ON_SUGAR = {"tibia_rad": -0.15, "tau_s": 0.15}
# The mouth touches: the labellum tip point within 0.06 mm of the floor (at full extension the
# lowest labellum vertex lies 0.047 mm below the tip point, so the labellum then touches).
TOUCH_HEIGHT_MM = 0.06


def config(arm: str, seed: int, *, study: str | None = None) -> dict:
    from feed_closed_test import config as loop_config

    study = STUDY if study is None else study
    blind_real = arm == "blind15"
    if blind_real:
        arm = "real15"
    # diagnostics and full10 = full8 + one change; blind10 and same10 = full10 + one control
    diag, arm = (
        arm,
        (
            "full8"
            if arm.startswith("diag_") or arm in ("full10", "blind10", "same10", *REAL)
            else arm
        ),
    )

    c = loop_config("sugar", seed)
    foods = tomllib.loads(Path("configs/food_brain.toml").read_text("utf-8"))["foods_mm"]
    c.update(max_duration_s=DURATION_S, foods_mm=foods, wind_sense_hz=80.0)
    if arm != "default":  # full, full2 .. full8
        c.update(
            motor_mapping="measured",
            extra_parts=["fly_reembodiment.cx_model:factory"],
            cx_model={"search_standin": True},
        )
    if arm == "full2":  # runs/find-food/PLAN-2.md: accumulating search turns, measured smell
        from odor_dn_trace import MEASURED

        c.update(MEASURED)
        c["cx_model"] = {"search_standin": True, "search_mode": "accumulate"}
    if arm in ("full3", "full4", "full5", "full6", "full7", "full8", "full9"):
        c["cx_model"] = {"search_standin": True, "search_mode": "pivot"}  # PLAN-3.md: pivots
    if arm in ("full4", "full5", "full6", "full7", "full8", "full9"):
        c["base_drive"] = 0.43  # PLAN-4.md: real walking speed, as in the wind tunnel (6 mm/s)
    if arm in (
        "full5",
        "full8",
        "full9",
    ):  # PLAN-5.md: foot-on-sugar stop (owner-approved, 2026-11-29)
        from feed_brake_test import BRAKE

        c["leg_sugar_brake"] = dict(BRAKE)
    if arm in ("full6", "full7"):  # PLAN-6.md: the stop at the measured on-sugar walking speed
        c["leg_sugar_brake"] = dict(MEASURED_BRAKE)
    if arm == "full7":  # PLAN-6.md: plus the mouth reaching when a foot tastes sugar
        c["proboscis"] = True
        c["proboscis_leg_extension"] = {"level": 1.0, "hold_s": 0.5}
    if arm in ("full8", "full9"):  # find-food-confirm/PLAN.md: mouth reaches as real flies feed
        c["proboscis"] = True
        c["proboscis_leg_extension"] = {"level": 1.0, "hold_s": 0.5}
        c["feeding_reach"] = {"head_mm": 1.0, "min_extension": 0.5}
    if arm == "full9":  # find-food-confirm/PLAN-2.md: kept hungry (measured starvation gains)
        c["hunger_hours"] = 24.0
    if diag == "diag_big":  # find-food-diag/PLAN.md: sugar patches the real assay's size
        c["food_radius_mm"] = 1.5
    if diag == "diag_odorcap":  # find-food-diag/PLAN.md: strong odor scaled to mid-range
        c["odor_level_cap"] = 0.2
    if diag in ("full10", "blind10", "same10", *REAL):  # confirm2: measured smell
        from odor_dn_trace import MEASURED

        c.update(MEASURED)
    if diag == "blind10" or blind_real:  # Both antennae receive zero odor. Wind is unchanged.
        c["odor_blind"] = True
    if diag == "same10":  # find-food-control2/PLAN.md: control, both antennae smell the mean
        c["same_odor_both_antennae"] = True
    if diag in REAL:  # find-food-real-short/PLAN.md: the mouth must touch
        c.pop("feeding_reach", None)  # withdrawn head-centre reach rule (confirm2, correction 2)
    if diag in ("real12", "real13", "real15"):  # + a stop on sugar of a real stop's length
        c["leg_sugar_brake"] = dict(c["leg_sugar_brake"], stop_s=dict(REAL_STOP_S))
    if diag == "real15":  # owner decisions 2026-11-30: real stop length + lower the body
        c["lower_on_sugar"] = dict(LOWER_ON_SUGAR)
    if diag in ("real13", "real14", "real15"):  # real-short2/PLAN.md: mouth reaches the floor
        c["proboscis_anatomical_hinge"] = True
        c["proboscis_touch_height_mm"] = TOUCH_HEIGHT_MM
    if study in TURNED:
        c["foods_mm"] = turned_foods(c["foods_mm"], seed)
    if study in (
        "confirm2",
        "control2",
        "real-short",
        "real-short2",
        "real-short3",
        "real-confirm",
        *TURNED,
    ):  # real size
        c["food_radius_mm"] = 1.5
    if study in (
        "confirm",
        "diag",
        "confirm2",
        "control2",
        "real-short",
        "real-short2",
        "real-short3",
        "real-confirm",
        *TURNED,
    ):
        c["record_feet_on_food"] = True
    return c


TURNED = ("turned", "turned-dry")


def turned_foods(foods: list, seed: int) -> list:
    """Every food turned about the start (the origin) so the first one lies 90 deg to the left
    of the start heading (+x) for even seeds, 90 deg to the right for odd seeds; distances,
    spacing and the wind (first food -> start) turn with them."""
    x0, y0 = foods[0][:2]
    turn = math.radians(90.0 if seed % 2 == 0 else -90.0) - math.atan2(y0, x0)
    c, s = math.cos(turn), math.sin(turn)
    return [[round(c * f[0] - s * f[1], 4), round(s * f[0] + c * f[1], 4), *f[2:]] for f in foods]


def run(arm: str, seed: int) -> None:
    from fly_reembodiment import foraging

    out = ROOT / f"{arm}{seed}"
    metrics = foraging.run_food_seeking(config(arm, seed), out, DATASET)
    print(arm, seed, "found", metrics.get("foods_found"), flush=True)


def check_run(folder: Path, arm: str, seed: int) -> str | None:
    """What is wrong with one trial's folder, or None if it is a complete run of this arm and
    seed (finished manifest, metrics and trace present, every setting of ``config(arm, seed)``
    as recorded in the manifest)."""
    if not folder.is_dir():
        return "missing"
    if not (folder / "manifest.json").exists():
        return "no manifest"
    manifest = json.loads((folder / "manifest.json").read_text("utf-8"))
    if manifest.get("status") != "complete":
        return f"manifest status {manifest.get('status')!r}"
    for name in ("metrics.json", "trace.jsonl"):
        if not (folder / name).exists():
            return f"no {name}"
    want = json.loads(json.dumps(config(arm, seed)))
    got = manifest.get("config") or {}
    differ = sorted(k for k in want if got.get(k) != want[k])
    return f"settings differ: {', '.join(differ)}" if differ else None


def verified_meal_times(rows: list[dict], settings: dict) -> list[float]:
    """A brain meal counts only with recorded mouth contact through its full feeding interval."""
    from fly_reembodiment.mouth_geometry import labellar_surface_wet
    from fly_reembodiment.pharynx import MIN_VERIFIED_SWALLOW

    dt = settings["coupling_s"]
    steps = math.ceil(round(settings["eat_s"] / dt, 9))
    radius = settings["food_radius_mm"]
    height = settings["proboscis_touch_height_mm"]
    native = settings.get("neural_control", False)
    physical_inlet = settings.get("native_labellar_inlet", False)
    surface_contact = settings.get("native_labellar_surface_contact", False)
    verified = []
    consumed_until = 0
    for index, onset in enumerate(rows):
        if not onset.get("eating") or index < consumed_until:
            continue
        if not native and index and rows[index - 1].get("eating"):
            continue
        meal = rows[index : index + steps]
        if len(meal) != steps:
            continue
        if physical_inlet:
            transport = [row["pharynx"] for row in meal]
            if (
                not all(step["mouth_wet"] is True and step["bout_start_s"] == onset["input_time_s"]
                        for step in transport)
                or math.fsum(step["swallowed_from_serving"] for step in transport) <= MIN_VERIFIED_SWALLOW
            ):
                continue
        if surface_contact and not all(
            labellar_surface_wet(row["pharynx"]["labellar_surfaces_mm"][edge], row["food_mm"], radius, height)
            for row in meal for edge in ("start", "end")
        ):
            continue
        if all(
            row.get("eating")
            and row.get("food_index") == onset["food_index"]
            and row.get("labellum_on_food") is True
            and (surface_contact or (row.get("labellum_distance_mm", math.inf) <= radius
                                     and row.get("labellum_height_mm", math.inf) <= height))
            and (not native or row.get("neural_motor", {}).get("eat") is True)
            and math.isclose(
                row["input_time_s"],
                onset["input_time_s"] + offset * dt,
                rel_tol=0,
                abs_tol=1e-9,
            )
            for offset, row in enumerate(meal)
        ):
            verified.append(onset["input_time_s"])
            consumed_until = index + steps
    return verified


def arm_summary(root: Path, arm: str, seeds) -> dict:
    problems, found, first, mouth, feet = {}, [], {}, [], []
    first_patch_foot_contact = {}
    for s in seeds:
        f = root / f"{arm}{s}"
        problem = check_run(f, arm, s)
        if problem:
            problems[s] = problem
            continue
        rows = [json.loads(x) for x in (f / "trace.jsonl").open()]
        if STUDY == "real-confirm":
            meals = verified_meal_times(rows, config(arm, s))
            found.append(len(meals))
            first[s] = meals[0] if meals else None
            first_patch_foot_contact[s] = next(
                (
                    r["input_time_s"]
                    for r in rows
                    if r.get("food_index") == 0 and r.get("feet_on_food")
                ),
                None,
            )
        else:
            m = json.loads((f / "metrics.json").read_text("utf-8"))
            found.append(int(m.get("foods_found", 0)))
            first[s] = next((r["input_time_s"] for r in rows if r.get("eating")), None)
        mouth.append(any(r.get("labellum_on_food") for r in rows))
        feet.append(any(r.get("feet_on_food") for r in rows))
    report = {
        "complete": not problems,
        "trials": len(first),
        "problems": problems,
        "trials_that_ate": sum(t is not None for t in first.values()),
        "trials_mouth_on_sugar": int(sum(mouth)),
        "trials_foot_on_sugar": int(sum(feet)),
        "foods_found_total": int(sum(found)),
        "first_meal_s": first,
    }
    if STUDY == "real-confirm":
        report["first_patch_foot_contact_s"] = first_patch_foot_contact
    return report


def judge(treatment: dict, control: dict, need: int = 4):
    """MET if the treatment ate in >= ``need`` trials and in more trials than the control, both
    arms complete; ``"incomplete"`` when either arm is not."""
    if not (treatment.get("complete") and control.get("complete")):
        return "incomplete"
    return bool(
        treatment["trials_that_ate"] >= need
        and treatment["trials_that_ate"] > control["trials_that_ate"]
    )


# summary field -> treatment arm (each judged against the default arm on the same seeds)
VERDICTS = {
    "met": "full",
    "met2": "full2",
    "met3": "full3",
    "met4": "full4",
    "met5": "full5",
    "met6": "full6",
    "met7": "full7",
    "met8": "full8",
    "met9": "full9",
    "met10": "full10",
}


# find-food-control2/PLAN.md: a control "removes" what full10 needs if it eats in at most this
# many of 16 trials (full10 ate in 9 of 16; 9 vs 3 is one-sided Fisher p = 0.033)
CONTROL_AT_MOST = 3


def judge_control(control: dict, reference: dict, at_most: int = CONTROL_AT_MOST):
    """True if the control ate in at most ``at_most`` trials, both arms complete."""
    if not (control.get("complete") and reference.get("complete")):
        return "incomplete"
    return bool(control["trials_that_ate"] <= at_most)


def judge_fisher(treatment: dict, control: dict, alpha: float = 0.05):
    """True if the treatment ate in more trials than the control with one-sided Fisher exact
    p < ``alpha``, both arms complete; ``"incomplete"`` otherwise."""
    if not (treatment.get("complete") and control.get("complete")):
        return "incomplete"
    from scipy.stats import fisher_exact

    a, n = treatment["trials_that_ate"], treatment["trials"]
    b, m = control["trials_that_ate"], control["trials"]
    return bool(fisher_exact([[a, n - a], [b, m - b]], alternative="greater")[1] < alpha)


def paired_smell_p(treatment: dict, control: dict, *, event: str = "first_meal_s") -> float | None:
    """One-sided exact test on complete pairs that disagree about the first recorded event."""
    if not (treatment["complete"] and control["complete"]):
        return None
    from scipy.stats import binomtest

    treated = treatment[event]
    blind = control[event]
    with_smell_only = sum(t is not None and blind[s] is None for s, t in treated.items())
    without_smell_only = sum(t is None and blind[s] is not None for s, t in treated.items())
    discordant = with_smell_only + without_smell_only
    if not discordant:
        return 1.0
    return float(binomtest(with_smell_only, discordant, alternative="greater").pvalue)


def summary(root: Path | None = None, seeds=None, arms=ARMS, write: bool = True) -> dict:
    root = ROOT if root is None else root
    seeds = SEEDS if seeds is None else seeds
    if STUDY == "control2":  # the controls, judged against full10 of confirm2 (same scene, seeds)
        arms = ("blind10", "same10")
    if STUDY in TURNED:  # find-food-turned/PLAN.md
        arms = ("full10", "blind10")
    if STUDY == "real-short3":
        arms = ("real15",)
    if STUDY == "real-confirm":
        arms = REAL_CONFIRM_ARMS
    out = {arm: arm_summary(root, arm, seeds) for arm in arms}
    for field, arm in VERDICTS.items():
        if arm in out and "default" in out:
            out[field] = judge(out[arm], out["default"], need=(len(seeds) + 1) // 2)
    if STUDY == "control2":
        out["full10_from_confirm2"] = ref = arm_summary(STUDIES["confirm2"][0], "full10", seeds)
        out["smell_needed"] = judge_control(out["blind10"], ref)
        out["smell_sides_needed"] = judge_control(out["same10"], ref)
    if STUDY in TURNED:
        out["met_turned"] = judge(out["full10"], out["blind10"], need=(len(seeds) + 1) // 2)
        out["smell_finds"] = judge_fisher(out["full10"], out["blind10"])
    if STUDY == "real-confirm":
        real, blind = (out[arm] for arm in REAL_CONFIRM_ARMS)
        out["met_feeding"] = judge(real, blind, need=(len(seeds) + 1) // 2)
        p = paired_smell_p(real, blind)
        out["paired_smell_p"] = p
        out["smell_improves_feeding"] = "incomplete" if p is None else p < 0.05
        out["paired_first_patch_foot_contact_p_exploratory"] = paired_smell_p(
            real, blind, event="first_patch_foot_contact_s"
        )
    if write:
        (root / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out, indent=1))
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--study", choices=STUDIES, default="debug")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    choices = (*ARMS, "blind15")
    r.add_argument("--arm", choices=choices, required=True)
    r.add_argument("--seed", type=int, required=True)
    sub.add_parser("summary")
    jb = sub.add_parser("jobs")
    jb.add_argument("--arms", nargs="+", choices=choices)
    a = p.parse_args()
    use_study(a.study)
    if a.cmd == "jobs":
        default_arms = REAL_CONFIRM_ARMS if a.study == "real-confirm" else ARMS
        arms = a.arms or default_arms
        pairs = ((arm, s) for arm in arms for s in SEEDS)
        if a.study == "real-confirm":
            pairs = ((arm, s) for s in SEEDS for arm in arms)
        for arm, s in pairs:
            print(
                f"{arm}{s}|uv run --frozen python scripts/find_food_test.py --study {a.study} "
                f"run --arm {arm} --seed {s}"
            )
    elif a.cmd == "run":
        run(a.arm, a.seed)
    else:
        summary()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
