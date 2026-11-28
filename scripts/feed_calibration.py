#!/usr/bin/env python3
"""Open-loop calibration of mouth taste -> eating, stopping and speed (runs/feed-calibration/PLAN.md).

    uv run --frozen python scripts/feed_calibration.py run --condition original \
        --seeds 500 501 502 503 --output <main>/runs/feed-calibration/original-a
    uv run --frozen python scripts/feed_calibration.py judge --root <main>/runs/feed-calibration

One whole brain per process. Every trial is 1.0 s in ten 0.1 s bins: walking-state drive on from
the start, smell on from the start (``on`` trials), taste on from 0.3 s. Counts of the groups of
configs/circuits/feeding_v783.json are saved per bin.
"""

import argparse
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
BIN_S, N_BINS, TASTE_BIN = 0.1, 10, 3
SUGAR_HZ, SUGAR_HIGH_HZ, BITTER_HZ = 50.0, 100.0, 40.0
SMELL_HZ = 140.0  # log encoder at intensity 0.70 = the food patch's reach distance (1.3 mm)
DN_DRIVE_HZ, DN_DRIVE_MV = 400.0, 2.0  # the loop's walking-state stand-in
DRIVEN_DNS = ("DNa01", "DNa02", "DNp09", "DNg97")
SEEDS_DEFAULT = list(range(500, 508))

TRIALS = {  # name: (taste, smell, silenced group)
    **{
        f"{t}_{s}": (t, s == "on", None)
        for t in ("none", "sugar", "bitter", "both")
        for s in ("off", "on")
    },
    "sugar100_on": ("sugar100", True, None),
    "silrelay_sugar_off": ("sugar", False, "relay"),
    "silrelay_sugar_on": ("sugar", True, "relay"),
    "silwalkoff_sugar_on": ("sugar", True, "walk_off"),
}
SHUFFLED_TRIALS = [k for k in TRIALS if k.split("_")[0] in ("none", "sugar", "bitter", "both")]


def groups(cfg: dict, smell: dict) -> dict:
    g = {
        "MN9": cfg["mn9_ids"],
        "proboscis_MN": cfg["proboscis_motor_ids"],
        "ingestion_MN": cfg["ingestion_motor_ids"],
        "walk_off": list(cfg["walk_off_candidates"]),
        "relay": cfg["relay_ids"],
    }
    for t, ids in cfg["walking_dn_ids"].items():
        g[t] = ids
    g["sugar_GRN"] = cfg["sugar_ids"]
    g["bitter_GRN"] = cfg["bitter_ids"]
    g["ORN"] = smell["input_ids"]["left"] + smell["input_ids"]["right"]
    return g


def run(args) -> int:
    import pandas as pd

    from fly_reembodiment.brain.fast import FastBrain
    from fly_reembodiment.slots import acquire_brain_slot

    cfg = json.loads((ROOT / "configs/circuits/feeding_v783.json").read_text("utf-8"))
    smell = json.loads((ROOT / "configs/circuits/olfactory_vinegar_v783.json").read_text("utf-8"))
    g = groups(cfg, smell)
    acquire_brain_slot(f"feed-calibration {args.condition} {args.seeds}")
    all_ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    shuffled = 1 if args.condition == "shuffled" else None
    brain = FastBrain(DATASET, all_ids, seed=args.seeds[0], shuffled_seed=shuffled)
    index = {x: i for i, x in enumerate(all_ids)}
    saved = sorted(
        {i for k, v in g.items() if k not in ("sugar_GRN", "bitter_GRN", "ORN") for i in v}
    )
    saved_idx = np.array([index[i] for i in saved])
    driven = [i for t in DRIVEN_DNS for i in cfg["walking_dn_ids"][t]]
    names = SHUFFLED_TRIALS if shuffled else list(TRIALS)
    args.output.mkdir(parents=True, exist_ok=False)
    counts, meta = [], []
    for seed in args.seeds:
        for name in names:
            taste, smell_on, silenced = TRIALS[name]
            brain.reset(seed=seed)
            if silenced:
                brain.silence(g[silenced])
            brain.set_drive_weight(driven, DN_DRIVE_MV, label="walking-state drive")
            base = dict.fromkeys(driven, DN_DRIVE_HZ)
            if smell_on:
                base.update(dict.fromkeys(g["ORN"], SMELL_HZ))
            taste_rates = {}
            if taste in ("sugar", "both"):
                taste_rates.update(dict.fromkeys(g["sugar_GRN"], SUGAR_HZ))
            if taste == "sugar100":
                taste_rates.update(dict.fromkeys(g["sugar_GRN"], SUGAR_HIGH_HZ))
            if taste in ("bitter", "both"):
                taste_rates.update(dict.fromkeys(g["bitter_GRN"], BITTER_HZ))
            per_bin = []
            for b in range(N_BINS):
                stim = dict(base)
                if b >= TASTE_BIN:
                    stim.update(taste_rates)
                brain.step(BIN_S, stim)
                per_bin.append(brain.last_all_counts[saved_idx].astype(np.int16))
            counts.append(np.stack(per_bin))
            meta.append({"seed": seed, "trial": name})
            print(json.dumps(meta[-1]), flush=True)
        np.savez_compressed(
            args.output / "counts.npz", counts=np.stack(counts), ids=np.array(saved)
        )
        (args.output / "report.json").write_text(
            json.dumps(
                {
                    "condition": args.condition,
                    "trials": meta,
                    "bin_s": BIN_S,
                    "taste_bin": TASTE_BIN,
                    "rates": {"sugar": SUGAR_HZ, "sugar100": SUGAR_HIGH_HZ, "bitter": BITTER_HZ},
                    "smell_hz": SMELL_HZ,
                    "dn_drive": [DN_DRIVE_HZ, DN_DRIVE_MV, list(DRIVEN_DNS)],
                    "brain": brain.metadata,
                },
                indent=1,
                default=str,
            ),
            "utf-8",
        )
    return 0


def load(root: Path, condition: str):
    """{(seed, trial): per-bin counts as DataFrame-like dict group -> (bins,) summed spikes}."""
    cfg = json.loads((ROOT / "configs/circuits/feeding_v783.json").read_text("utf-8"))
    smell = json.loads((ROOT / "configs/circuits/olfactory_vinegar_v783.json").read_text("utf-8"))
    g = groups(cfg, smell)
    out = {}
    for d in sorted(root.glob(f"{condition}-*")):
        z = np.load(d / "counts.npz")
        ids = list(z["ids"])
        pos = {i: k for k, i in enumerate(ids)}
        meta = json.loads((d / "report.json").read_text("utf-8"))["trials"]
        for k, m in enumerate(meta):
            arr = z["counts"][k].astype(float)  # (bins, neurons)
            res = {}
            for name, members in g.items():
                if name in ("sugar_GRN", "bitter_GRN", "ORN"):
                    continue
                cols = [pos[i] for i in members]
                res[name] = arr[:, cols].sum(1)  # spikes per 0.1 s bin, summed over group
                res[name + "/n"] = len(cols)
            out[(m["seed"], m["trial"])] = res
    return out, g


def hz(res, group, bins):
    """Mean per-neuron rate (Hz) of a group over the given bins."""
    return float(res[group][bins].sum() / (len(bins) * BIN_S) / res[group + "/n"])


def judge(args) -> int:
    orig, _ = load(args.root, "original")
    shuf, _ = load(args.root, "shuffled")
    seeds = sorted({s for s, _ in orig})
    post = list(range(TASTE_BIN + 1, N_BINS))  # skip the first bin after taste onset (latency)
    out = {"seeds": seeds, "post_bins": post, "rules": {}}

    def lift(data, taste, smell, group, seed):
        a = data[(seed, f"{taste}_{smell}")]
        n = data[(seed, f"none_{smell}")]
        return hz(a, group, post) - hz(n, group, post)

    def wins(group, taste, smell, sign=1):
        return sum(
            sign * lift(orig, taste, smell, group, s) > sign * lift(shuf, taste, smell, group, s)
            for s in seeds
        )

    def stats(vals):
        v = np.array(vals)
        return {"mean": float(v.mean()), "per_seed": [round(float(x), 2) for x in v]}

    # R1 eating
    for smell in ("off", "on"):
        for grp in ("MN9", "proboscis_MN"):
            sugar = [lift(orig, "sugar", smell, grp, s) for s in seeds]
            r = stats(sugar)
            r["beats_shuffled_in"] = wins(grp, "sugar", smell)
            r["carries"] = bool(
                np.mean(sugar) >= 5.0
                and sum(x >= 5.0 for x in sugar) >= 7
                and r["beats_shuffled_in"] >= 7
            )
            out["rules"][f"R1_eat_sugar_{grp}_smell_{smell}"] = r
        bit = [lift(orig, "bitter", smell, "MN9", s) for s in seeds]
        both = [lift(orig, "both", smell, "MN9", s) for s in seeds]
        sug = [lift(orig, "sugar", smell, "MN9", s) for s in seeds]
        out["rules"][f"R1b_bitter_alone_MN9_smell_{smell}"] = {
            **stats(bit),
            "passes": bool(np.mean(bit) < 2.0),
        }
        out["rules"][f"R1c_both_below_sugar_MN9_smell_{smell}"] = {
            **stats(both),
            "lower_than_sugar_in": int(sum(b < s for b, s in zip(both, sug, strict=True))),
            "passes": bool(sum(b < s for b, s in zip(both, sug, strict=True)) >= 7),
        }
        sil = [
            hz(orig[(s, f"silrelay_sugar_{smell}")], "MN9", post)
            - hz(orig[(s, f"none_{smell}")], "MN9", post)
            for s in seeds
        ]
        out["rules"][f"R1d_silenced_relay_MN9_smell_{smell}"] = {
            **stats(sil),
            "passes": bool(np.mean(sil) <= 1.0),
        }
    # R2 stop: walk-OFF candidates up, walking DNs down
    for smell in ("off", "on"):
        up = [lift(orig, "sugar", smell, "walk_off", s) for s in seeds]
        r = {**stats(up), "beats_shuffled_in": wins("walk_off", "sugar", smell)}
        r["carries"] = bool(
            np.mean(up) >= 2.0 and sum(x >= 2.0 for x in up) >= 7 and r["beats_shuffled_in"] >= 7
        )
        out["rules"][f"R2a_walkoff_up_smell_{smell}"] = r
        for dn in ("DNg97", "DNp09", "DNa01", "DNa02"):
            drop, rel = [], []
            for s in seeds:
                base = hz(orig[(s, f"none_{smell}")], dn, post)
                took = hz(orig[(s, f"sugar_{smell}")], dn, post)
                drop.append(base - took)
                rel.append((base - took) / base if base > 0 else 0.0)
            ok = sum(d >= 2.0 and q >= 0.2 for d, q in zip(drop, rel, strict=True))
            sh = sum(
                (lift(orig, "sugar", smell, dn, s) < lift(shuf, "sugar", smell, dn, s))
                for s in seeds
            )
            out["rules"][f"R2b_{dn}_drop_smell_{smell}"] = {
                **stats(drop),
                "mean_relative": float(np.mean(rel)),
                "seeds_ge_2Hz_and_20pct": int(ok),
                "beats_shuffled_in": int(sh),
                "carries": bool(ok >= 7 and sh >= 7),
            }
        if smell == "on":
            c = [
                hz(orig[(s, "silwalkoff_sugar_on")], "DNg97", post)
                - hz(orig[(s, "sugar_on")], "DNg97", post)
                for s in seeds
            ]
            out["rules"]["R2c_silencing_walkoff_restores_DNg97"] = stats(c)
    # R3 speed: smell on vs off (no taste) in the walking neurons
    for dn in ("DNg97", "DNp09", "DNa01", "DNa02", "MDN"):
        d = [
            hz(orig[(s, "none_on")], dn, post) - hz(orig[(s, "none_off")], dn, post) for s in seeds
        ]
        dsh = [
            hz(shuf[(s, "none_on")], dn, post) - hz(shuf[(s, "none_off")], dn, post) for s in seeds
        ]
        base = np.mean([hz(orig[(s, "none_off")], dn, post) for s in seeds])
        out["rules"][f"R3_smell_on_minus_off_{dn}"] = {
            **stats(d),
            "baseline_hz": float(base),
            "shuffled_mean": float(np.mean(dsh)),
            "seeds_ge_2Hz_and_10pct": int(sum(x >= 2.0 and x >= 0.1 * base for x in d)),
            "carries": bool(
                sum(x >= 2.0 and x >= 0.1 * base for x in d) >= 7 and np.mean(d) > np.mean(dsh)
            ),
        }

    # Eat-decision threshold: spikes of MN9 in a 0.2 s window (two bins) of 'none' trials
    # (both smell states, post bins) set the false-alarm limit; sugar windows give the hit rate.
    def windows(trial_names, group):
        w = []
        for s in seeds:
            for t in trial_names:
                c = orig[(s, t)][group]
                w += [c[b] + c[b + 1] for b in range(TASTE_BIN, N_BINS - 1)]
        return np.array(w)

    for grp in ("MN9", "proboscis_MN"):
        quiet = windows(["none_off", "none_on", "bitter_off", "bitter_on"], grp)
        sug = windows(["sugar_off", "sugar_on"], grp)
        k = int(quiet.max()) + 1
        out["rules"][f"R4_eat_threshold_{grp}"] = {
            "min_spikes_per_0.2s_window": k,
            "rule": "one more than the most spikes seen in any 0.2 s window without sugar",
            "false_alarm_windows": int((quiet >= k).sum()),
            "n_quiet_windows": len(quiet),
            "sugar_hit_rate": float((sug >= k).mean()),
            "sugar_hit_rate_smell_on": float((windows(["sugar_on"], grp) >= k).mean()),
            "sugar_hit_rate_smell_off": float((windows(["sugar_off"], grp) >= k).mean()),
        }
    # Time course of the walking-neuron drop (mean over seeds, per 0.1 s bin)
    for dn in ("DNg97", "DNp09"):
        for smell in ("on",):
            out.setdefault("time_course_hz", {})[f"{dn}_smell_{smell}"] = {
                t: [
                    round(
                        float(
                            np.mean(
                                [
                                    orig[(s, f"{t}_{smell}")][dn][b]
                                    / BIN_S
                                    / orig[(s, f"{t}_{smell}")][dn + "/n"]
                                    for s in seeds
                                ]
                            )
                        ),
                        1,
                    )
                    for b in range(N_BINS)
                ]
                for t in ("none", "sugar", "bitter", "both")
            }
    args.root.joinpath("summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out, indent=1))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--condition", choices=["original", "shuffled"], required=True)
    r.add_argument("--seeds", type=int, nargs="+", default=SEEDS_DEFAULT)
    r.add_argument("--output", type=Path, required=True)
    j = sub.add_parser("judge")
    j.add_argument("--root", type=Path, required=True)
    args = p.parse_args()
    return {"run": run, "judge": judge}[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
