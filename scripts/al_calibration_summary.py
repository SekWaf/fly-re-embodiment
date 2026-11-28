#!/usr/bin/env python3
"""Plot and tabulate al_calibration.py runs: model DM1 relay-neuron rate against the
measured curve (Olsen et al. 2010, Fig. 1B, DM1), for each receptor factor k, for each
variant (source signs, local neurons re-signed, diagnostic feedback cut). The
unstimulated VA2 relay neuron shows spread across glomeruli.

    uv run --frozen python scripts/al_calibration_summary.py runs/al-cal/*/report.json \\
        --output runs/al-cal/summary.json --plot docs/results/2026-11-24-relay-calibration.png
"""

import argparse
import json
from pathlib import Path

import numpy as np

VARIANTS = {
    "source": "Signs as in the source data",
    "resign": "Local neurons re-signed by annotated transmitter",
    "cut": "Diagnostic: excitatory feedback in the antennal lobe cut",
    "measured": "Measured: chemical links that are electrical or absent in flies removed",
    "scaled": "Measured, and remaining local feedback scaled down (fitted)",
}
FEEDBACK_STYLE = {1.0: "-", 0.3: "--", 0.1: "-.", 0.03: ":"}
K_COLORS = [
    "#2a78d6",
    "#eb6834",
    "#1baf7a",
    "#eda100",
    "#e87ba4",
    "#008300",
    "#6250d6",
    "#e34948",
]  # categorical slots 1-8, assigned by k value so a k keeps its colour in every panel


def pn_hz(trial: dict, kind: str) -> float:
    h = trial["hz_per_neuron"]
    return (h[f"{kind} left"] + h[f"{kind} right"]) / 2


def variant(trial: dict) -> str:
    if trial.get("measured_al"):
        return "measured" if trial.get("al_feedback_scale", 1.0) == 1.0 else "scaled"
    if trial.get("cut_al_recurrence"):
        return "cut"
    return "resign" if trial.get("resign_local") else "source"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("reports", type=Path, nargs="+")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args()
    trials, target = [], None
    for path in args.reports:
        report = json.loads(path.read_text("utf-8"))
        target = report["target"]
        trials += report["trials"]
    rows = {}
    for t in trials:
        feedback = 1.0 if variant(t) != "scaled" else t["al_feedback_scale"]
        key = (variant(t), t["k"], feedback, t["orn_hz"])
        rows.setdefault(key, []).append(t)
    table = []
    for (var, k, feedback, rate), ts in sorted(rows.items()):
        table.append(
            {
                "variant": var,
                "k": k,
                "feedback_scale": feedback,
                "orn_hz": rate,
                "seeds": [t["seed"] for t in ts],
                "dm1_pn_hz": float(np.mean([pn_hz(t, "DM1_lPN") for t in ts])),
                "va2_pn_hz": float(np.mean([pn_hz(t, "VA2_adPN") for t in ts])),
                "dna02_hz": float(np.mean([pn_hz(t, "DNa02") for t in ts])),
                "all_relay_hz": float(
                    np.mean([t["hz_per_neuron"].get("all ALPN", np.nan) for t in ts])
                ),
                "all_local_hz": float(
                    np.mean([t["hz_per_neuron"].get("all ALLN", np.nan) for t in ts])
                ),
                "measured_dm1_pn_hz": ts[0]["measured_dm1_pn_hz"],
            }
        )
    fits = {}
    for row in table:
        fits.setdefault((row["variant"], row["k"], row["feedback_scale"]), []).append(
            row["dm1_pn_hz"] - row["measured_dm1_pn_hz"]
        )
    summary = {
        "target": target,
        "rows": table,
        "rms_error_hz": [
            {
                "variant": r,
                "k": k,
                "feedback_scale": f,
                "rms": float(np.sqrt(np.mean(np.square(e)))),
            }
            for (r, k, f), e in sorted(fits.items())
        ],
    }
    text = json.dumps(summary, indent=1)
    print(text)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8", newline="\n")
    if args.plot:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        panels = [v for v in VARIANTS if any(r["variant"] == v for r in table)]
        all_ks = sorted({r["k"] for r in table})
        if len(all_ks) > len(K_COLORS):
            raise ValueError("more receptor factors than categorical colours")
        color_of = dict(zip(all_ks, K_COLORS, strict=False))
        ncols = min(3, len(panels))
        nrows = -(-len(panels) // ncols)
        fig, axes = plt.subplots(nrows, ncols, figsize=(6.4 * ncols, 6.4 * nrows), squeeze=False)
        for ax in axes.flat[len(panels) :]:
            ax.axis("off")
        x = np.linspace(0, 110, 200)
        curve = target["rmax_hz"] * x**1.5 / (x**1.5 + target["sigma_hz"] ** 1.5)
        for ax, var in zip(axes.flat, panels, strict=False):
            ax.plot(x, curve, color="#222", lw=2.5, label="measured DM1 relay (Olsen 2010 fit)")
            lines = sorted({(r["k"], r["feedback_scale"]) for r in table if r["variant"] == var})
            for k, feedback in lines:
                color = color_of[k]
                pts = [
                    r
                    for r in table
                    if r["variant"] == var and r["k"] == k and r["feedback_scale"] == feedback
                ]
                label = f"model, receptor strength x{k:g}"
                if var == "scaled":
                    label += f", local feedback x{feedback:g}"
                ax.plot(
                    [r["orn_hz"] for r in pts],
                    [r["dm1_pn_hz"] for r in pts],
                    "o" + FEEDBACK_STYLE.get(feedback, "-"),
                    color=color,
                    label=label,
                )
                ax.plot(
                    [r["orn_hz"] for r in pts],
                    [r["va2_pn_hz"] for r in pts],
                    "x:",
                    color=color,
                    alpha=0.8,
                )
            local = [r["all_local_hz"] for r in table if r["variant"] == var]
            local = max((v for v in local if np.isfinite(v)), default=0.0)
            if local > 50:
                ax.text(
                    0.03,
                    0.97,
                    f"local neurons switched on: up to {local:.0f} Hz on average",
                    transform=ax.transAxes,
                    va="top",
                    fontsize=8.5,
                )
            ax.set_xlim(0, 110)
            ax.set_ylim(-5, 275)
            ax.set_xlabel("receptor neuron firing rate (Hz)")
            ax.set_ylabel("relay neuron firing rate (Hz)")
            ax.set_title(VARIANTS[var], fontsize=10)
            ax.grid(alpha=0.2)
            ax.legend(
                fontsize=7.5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2
            )
        fig.suptitle(
            "DM1 receptors on both antennae driven at a fixed rate. Dots: DM1 relay; "
            "crosses: unstimulated VA2 relay. Balanced + 40% brain, 0.5 s, 2 seeds",
            fontsize=10,
        )
        fig.tight_layout()
        fig.savefig(args.plot, dpi=130)
        plt.close(fig)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
