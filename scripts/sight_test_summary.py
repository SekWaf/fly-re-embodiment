#!/usr/bin/env python3
"""Summarise the sight test (runs/sight-test/PLAN.md): does the food's side change where
the fly ends up, with and without sight?

Scans complete ``runs/watch-food-brain-*`` folders made with the balanced + 40% brain
and 3 s runs, keeps one run per (senses, food side, seed), and compares the final
sideways position (+ = left of the start line) between food-left and food-right runs
with a two-sided Mann-Whitney U test. Also counts runs ending on the food's side
(exact binomial test against 50%).

Groups: "smell" and "all" senses with the unmodified antennal lobe and DM1/VA2 input,
and "calibrated": smell with a calibrated antennal lobe (``--antennal-lobe`` other than
source, or a receptor factor) and the six-channel vinegar input
(runs/closed-loop-vinegar6/PLAN-repeat.md). ``--calibrated-seeds`` keeps only the
pre-registered seeds of that group.

    uv run --frozen python scripts/sight_test_summary.py --output runs/sight-test/summary.json \
        --plot docs/results/2026-11-23-sight-test.png
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import binomtest, mannwhitneyu

ROOT = Path(__file__).resolve().parents[1]
SIDE_COLOR = {"left": "#2a78d6", "right": "#eb6834"}  # validated categorical slots 1, 2
SENSES_TITLE = {
    "smell": "Smell only",
    "all": "Smell + sight + taste",
    "calibrated": "Smell, calibrated relay, six vinegar channels",
}


def collect(runs_dir: Path, calibrated_seeds=None) -> dict:
    groups: dict = {}
    for folder in sorted(runs_dir.glob("watch-food-brain-*")):
        manifest_path, metrics_path = folder / "manifest.json", folder / "metrics.json"
        if not manifest_path.exists() or not metrics_path.exists():
            continue  # incomplete run
        manifest = json.loads(manifest_path.read_text("utf-8"))
        config = manifest["config"]
        if not (
            config.get("brain_balance")
            and config.get("ipsi_boost") == 1.4
            and config.get("max_duration_s") == 3.0
            and manifest.get("status") == "complete"
        ):
            continue
        metrics = json.loads(metrics_path.read_text("utf-8"))
        senses = "all" if config.get("senses", ["smell"]) != ["smell"] else "smell"
        calibrated = (
            config.get("antennal_lobe", "source") != "source"
            or config.get("receptor_factor", 1.0) != 1.0
            or config.get("al_feedback_scale", 1.0) != 1.0
        )
        six = "vinegar6" in config.get("circuit", "")
        if calibrated or six:
            if not (calibrated and six and senses == "smell"):
                continue  # a mixed setting not part of either test
            if calibrated_seeds is not None and config["seed"] not in calibrated_seeds:
                continue
            senses = "calibrated"
        side = "left" if config["foods_mm"][0][1] > 0 else "right"
        key = (senses, side)
        seed = config["seed"]
        has_replay = (folder / "replay.npz").exists()
        earlier = groups.setdefault(key, {}).get(seed)
        if earlier and (earlier["has_replay"] or not has_replay):
            continue  # an identical repeat (same settings, same seed): count once,
            # preferring the copy that saved its path for plotting
        groups[key][seed] = {
            "run": folder.name,
            "final_y_mm": metrics["displacement_mm"][1],
            "found": metrics["foods_found"],
            "foods_mm": config["foods_mm"],
            "has_replay": has_replay,
        }
    return {key: dict(sorted(runs.items())) for key, runs in groups.items()}


def plot(groups: dict, tests: dict, runs_dir: Path, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    shown = [g for g in SENSES_TITLE if any(k[0] == g for k in groups)][:2]
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.2), gridspec_kw={"width_ratios": [1, 1, 0.9]})
    for ax, senses in zip(axes[:2], shown, strict=False):
        for side in ("left", "right"):
            runs = groups.get((senses, side), {})
            color = SIDE_COLOR[side]
            for run in runs.values():
                trail = np.load(runs_dir / run["run"] / "replay.npz")["trail"]
                ax.plot(trail[:, 1], trail[:, 2], color=color, lw=1.2, alpha=0.75)
                ax.plot(trail[-1, 1], trail[-1, 2], "o", color=color, ms=4)
            if runs:
                foods = np.array(next(iter(runs.values()))["foods_mm"])
                ax.scatter(
                    foods[:, 0],
                    foods[:, 1],
                    s=140,
                    marker="s",
                    facecolor="none",
                    edgecolor=color,
                    lw=2,
                    label=f"food {side} ({len(runs)} runs)",
                )
                ax.scatter(*foods[0], s=140, marker="s", color=color, alpha=0.35)
        ax.axhline(0, color="#999", lw=0.8, ls="--")
        ax.plot(0, 0, "k^", ms=8)
        ax.set_title(f"{SENSES_TITLE[senses]}  (filled square = first patch)", fontsize=10)
        ax.set_xlabel("forward (mm)")
        ax.set_ylabel("sideways (mm, + = left)")
        ax.set_xlim(-3, 42)
        ax.set_ylim(-44, 34)
        ax.set_aspect("equal")
        ax.legend(loc="lower left", fontsize=9, frameon=False)
        ax.grid(alpha=0.2)
    ax = axes[2]
    rng = np.random.default_rng(0)
    for i, senses in enumerate(shown):
        for j, side in enumerate(("left", "right")):
            ys = [r["final_y_mm"] for r in groups.get((senses, side), {}).values()]
            x = i * 2.6 + j
            ax.scatter(
                x + rng.uniform(-0.15, 0.15, len(ys)),
                ys,
                s=36,
                color=SIDE_COLOR[side],
                edgecolor="white",
                lw=1,
                zorder=3,
            )
            if ys:
                ax.hlines(np.median(ys), x - 0.3, x + 0.3, color="#222", lw=2)
        test = tests.get(senses)
        if test:
            label = f"{SENSES_TITLE[senses]}\np = {test['p_two_sided']:.2f}"
            ax.text(
                i * 2.6 + 0.5,
                36,
                label.replace(", ", ",\n", 1),
                ha="center",
                va="center",
                fontsize=9,
            )
    ax.axhline(0, color="#999", lw=0.8, ls="--")
    ax.set_xticks([0, 1, 2.6, 3.6])
    ax.set_xticklabels(["food\nleft", "food\nright"] * 2)
    ax.set_ylim(-32, 41)
    ax.set_ylabel("final sideways position (mm, + = left)")
    ax.set_title("Where each run ended (bar = median)")
    ax.grid(axis="y", alpha=0.2)
    fig.suptitle(
        "Balanced + 40% brain, 3 s runs: does the food's side change where the "
        "fly ends up?  (p: two-sided Mann-Whitney, pre-set threshold 0.05)",
        fontsize=11,
    )
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, default=ROOT / "runs")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--plot", type=Path, help="also draw paths and end points (PNG)")
    parser.add_argument(
        "--groups", nargs="+", choices=list(SENSES_TITLE), default=list(SENSES_TITLE)
    )
    parser.add_argument("--calibrated-seeds", type=int, nargs="+")
    args = parser.parse_args()
    groups = collect(args.runs, args.calibrated_seeds)
    groups = {k: v for k, v in groups.items() if k[0] in args.groups}
    summary = {"groups": {}, "tests": {}}
    for (senses, side), runs in sorted(groups.items()):
        ys = [r["final_y_mm"] for r in runs.values()]
        on_food_side = sum((y > 0) == (side == "left") for y in ys)
        summary["groups"][f"{senses} / food {side}"] = {
            "seeds": sorted(runs),
            "final_y_mm": [round(y, 2) for y in ys],
            "on_food_side": on_food_side,
            "found_first_food": sum(r["found"] > 0 for r in runs.values()),
            "runs": [r["run"] for r in runs.values()],
        }
    for senses in SENSES_TITLE:
        left = [r["final_y_mm"] for r in groups.get((senses, "left"), {}).values()]
        right = [r["final_y_mm"] for r in groups.get((senses, "right"), {}).values()]
        if len(left) < 2 or len(right) < 2:
            continue
        u = mannwhitneyu(left, right, alternative="two-sided")
        hits = sum(y > 0 for y in left) + sum(y < 0 for y in right)
        binom = binomtest(hits, len(left) + len(right), 0.5, alternative="greater")
        summary["tests"][senses] = {
            "n_left": len(left),
            "n_right": len(right),
            "median_final_y_food_left": float(np.median(left)),
            "median_final_y_food_right": float(np.median(right)),
            "mann_whitney_u": float(u.statistic),
            "p_two_sided": float(u.pvalue),
            "ends_on_food_side": f"{hits} of {len(left) + len(right)}",
            "binomial_p_greater_than_half": float(binom.pvalue),
        }
    if args.plot:
        plot(groups, summary["tests"], args.runs, args.plot)
    text = json.dumps(summary, indent=2)
    print(text)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
