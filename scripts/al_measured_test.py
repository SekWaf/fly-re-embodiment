#!/usr/bin/env python3
"""Open-loop smell test of the measured receptor input and antennal lobe (runs/al-measured).

One brain per process, built exactly as the food scene builds it (``foraging.make_brain``) from
the walking runs' settings plus ``--set key=value`` overrides. The measured receptor sense
(``orn.OrnSense``) is driven with an odor step: 1.0 s of no odor, 1.0 s at intensity c on both
antennae (or on one), 1.5 s of no odor, in 20 ms steps like the loop. Every trial starts from
the same rested state (2 s of resting receptor firing first). Records the mean rate of cell
groups in 100 ms bins.

    uv run --frozen python scripts/al_measured_test.py --name legacy --seeds 900 901 \
        --set antennal_lobe=cut --set receptor_factor=0.16 --out runs/al-measured/legacy
"""

import argparse
import json
import tomllib
from pathlib import Path

import numpy as np

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
VINEGAR = ("DM1", "DM4", "DP1m", "DM2", "VA2", "VM2")
CONCENTRATIONS = (0.0, 0.01, 0.03, 0.1, 0.3, 1.0)
PRE_S, ON_S, OFF_S, BIN_S, STEP_S = 1.0, 1.0, 1.5, 0.1, 0.02


def base_config(seed: int) -> dict:
    config = tomllib.loads(Path("configs/food_brain.toml").read_text(encoding="utf-8"))
    config.update(
        engine="fast",
        seed=seed,
        brain_balance=True,
        ipsi_boost=1.4,
        drop_one_sided=True,
        circuit="configs/circuits/olfactory_vinegar6_v783.json",
        orn_model="measured",
        orn_spontaneous_hz=8.0,
    )
    return config


def parse_value(text: str):
    return json.loads(text) if text[:1] in "[{0123456789-" or text in ("true", "false") else text


def groups_of(table, sim):
    ct = table.cell_type.fillna("")

    def ids(mask):
        return [i for i in table.index[mask] if i in sim]

    out = {}
    for side, s in (("left", "L"), ("right", "R")):
        on_side = table.side == side
        out[f"PN_vinegar_{s}"] = ids(
            on_side & (table.cell_class == "ALPN") & ct.str.match("^(" + "|".join(VINEGAR) + ")_")
        )
        out[f"PN_DM1_{s}"] = ids(on_side & (ct == "DM1_lPN"))
        out[f"DNa02_{s}"] = ids(on_side & (ct == "DNa02"))
        out[f"DNa01_{s}"] = ids(on_side & (ct == "DNa01"))
    out["PN_all"] = ids(table.cell_class == "ALPN")
    out["PN_other"] = [
        i for i in out["PN_all"] if i not in set(out["PN_vinegar_L"] + out["PN_vinegar_R"])
    ]
    out["ALLN_excitatory"] = ids(
        (table.cell_class == "ALLN")
        & table.top_nt.isin(["acetylcholine", "dopamine", "serotonin", "octopamine"])
    )
    out["ALLN_inhibitory"] = ids(
        (table.cell_class == "ALLN") & table.top_nt.isin(["gaba", "glutamate"])
    )
    out["FB5AB"] = ids(ct == "FB5AB")
    out["ORN_all"] = ids(ct.str.startswith("ORN_"))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--name")
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    parser.add_argument("--concentrations", type=float, nargs="+", default=list(CONCENTRATIONS))
    parser.add_argument("--sides", action="store_true", help="also left-only and right-only at 0.3")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--resume", action="store_true", help="skip seeds already in OUT/report.json"
    )
    parser.add_argument(
        "--multi",
        type=Path,
        help="JSON list of {name, set: [KEY=VALUE, ...]}: run each in this one process "
        "(one brain slot); results go to OUT/<name>",
    )
    args = parser.parse_args()
    if not args.multi:
        return run(args)
    import copy
    import gc

    for cond in json.loads(args.multi.read_text("utf-8")):
        one = copy.copy(args)
        one.name, one.set, one.out = cond["name"], cond["set"], args.out / cond["name"]
        run(one)
        gc.collect()
    return 0


def run(args) -> int:
    from fly_reembodiment import foraging
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain.fast import _seed
    from fly_reembodiment.pipeline import StepContext

    config = base_config(args.seeds[0])
    for item in args.set:
        key, value = item.split("=", 1)
        config[key] = parse_value(value)
    brain, circuit = foraging.make_brain(config, DATASET)
    parts = foraging.make_parts(config, DATASET, circuit, plume_mode=False)
    sense = parts.senses[0]
    sense.attach(brain, None)
    table = al.load_annotations(DATASET)
    pos = {x: i for i, x in enumerate(brain.neuron_ids)}
    groups = groups_of(table, set(brain.neuron_ids))
    gidx = {g: np.array([pos[i] for i in m]) for g, m in groups.items() if m}
    gidx["BRAIN"] = np.arange(len(brain.neuron_ids))
    built = brain.get_state()
    import copy

    fresh_sense = copy.deepcopy(sense)
    trials = [(f"both_{c:g}", (c, c)) for c in args.concentrations]
    if args.sides:
        trials += [("left_0.3", (0.3, 0.0)), ("right_0.3", (0.0, 0.3))]
    n_pre, n_on, n_off = (round(x / STEP_S) for x in (PRE_S, ON_S, OFF_S))
    per_bin = round(BIN_S / STEP_S)
    results = []

    def save():
        args.out.mkdir(parents=True, exist_ok=True)
        report = {
            "name": args.name,
            "overrides": args.set,
            "seeds": args.seeds,
            "bin_s": BIN_S,
            "pre_s": PRE_S,
            "on_s": ON_S,
            "off_s": OFF_S,
            "group_sizes": {g: len(m) for g, m in groups.items()},
            "brain_changes": {
                k: brain.metadata[k]
                for k in ("scaled_connections", "gap_junctions", "short_term_depression")
                if k in brain.metadata
            },
            "results": results,
        }
        (args.out / "report.json").write_text(json.dumps(report), "utf-8")

    if args.resume and (args.out / "report.json").exists():
        results = json.loads((args.out / "report.json").read_text("utf-8"))["results"]
    finished = {r["seed"] for r in results}
    for seed in args.seeds:
        if seed in finished:
            continue
        brain.set_state(built)
        _seed(seed)
        s = copy.deepcopy(fresh_sense)
        for _ in range(round(2.0 / STEP_S)):  # rest: resting receptor firing only
            brain.step(STEP_S, s.stimulus(StepContext(0, STEP_S, None, None, None, (0.0, 0.0))))
        warmed = brain.get_state()
        for name, odor in trials:
            brain.set_state(warmed)
            s = copy.deepcopy(fresh_sense)
            for _ in range(round(2.0 / STEP_S)):  # same warm-up for the sense's own state
                s.stimulus(StepContext(0, STEP_S, None, None, None, (0.0, 0.0)))
            series = {g: [] for g in gidx}
            acc = {g: 0.0 for g in gidx}
            for k in range(n_pre + n_on + n_off):
                o = odor if n_pre <= k < n_pre + n_on else (0.0, 0.0)
                brain.step(STEP_S, s.stimulus(StepContext(k * STEP_S, STEP_S, None, None, None, o)))
                c = brain.last_all_counts
                for g, idx in gidx.items():
                    acc[g] += float(c[idx].mean()) / STEP_S
                if (k + 1) % per_bin == 0:
                    for g in gidx:
                        series[g].append(acc[g] / per_bin)
                        acc[g] = 0.0
            results.append({"seed": seed, "trial": name, "odor": odor, "bins_hz": series})
            lo, hi = round(PRE_S / BIN_S) + 2, round((PRE_S + ON_S) / BIN_S)
            on = {g: round(float(np.mean(v[lo:hi])), 1) for g, v in series.items()}
            print(
                args.name,
                seed,
                name,
                "PNvin",
                on["PN_vinegar_L"],
                "ALLNe",
                on["ALLN_excitatory"],
                "FB5AB",
                on["FB5AB"],
                "DNa02",
                on["DNa02_L"],
                "brain",
                on["BRAIN"],
                flush=True,
            )
        save()
    save()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
