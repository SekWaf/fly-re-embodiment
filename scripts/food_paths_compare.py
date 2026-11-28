#!/usr/bin/env python3
"""Every finished food-search run, grouped by setting, seen from above: one panel per
setting, all runs drawn (none picked), food on the left in blue, on the right in orange.

Settings: hand-made steering rule (no neurons); whole brain with the original wiring;
balanced + 40% with smell; balanced + 40% with smell, sight and taste; calibrated
antennal lobe with six vinegar channels. Brain runs are 3 s; longer hand-made runs are
cut at 3 s. One run per (setting, food side, seed). Paths come from ``replay.npz`` or,
without it, from ``trace.jsonl`` (20 ms steps).

    uv run --frozen python scripts/food_paths_compare.py --plot docs/results/food-paths.png \\
        --video runs/food-paths.mp4
"""

import argparse
import json
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SIDE_COLOR = {"left": "#2a78d6", "right": "#eb6834"}  # categorical slots 1, 2
SETTINGS = {
    "handmade": "Hand-made rule, no neurons",
    "original": "Whole brain, original wiring",
    "balanced": "Balanced + 40%, smell",
    "allsenses": "Balanced + 40%, smell + sight + taste",
    "calibrated": "Calibrated relay, six vinegar channels",
    "eon_original": "Eon-style scene, unbalanced brain, dust on one antenna",
    "eon_balanced": "Eon-style scene, balanced brain, dust on both antennae",
    "eon_6s": "Eon-style scene, balanced brain, grooming to the end, 6 s",
    "eon_6s_lean": "Same, with the left lean (0.26) subtracted",
    "wind_body": "Wind + plume, published walking model, no brain",
    "wind_brain": "Wind + plume, walking model steers; brain senses, grooms, eats",
    "plume_brain": "Wind + plume, the brain steers (turning neurons lifted)",
    "plume_brain_control": "Brain steers, both antennae smell the same (no side information)",
    "plume_brain_wind": "Brain steers, smell + wind felt by the antennae",
    "plume_brain_wind_lean": "Same, left lean (0.034) removed at the readout",
    "plume_brain_twosided": "Brain steers by smell, one-sided connections removed",
    "plume_brain_twosided_swapped": "Same, antennae swapped (smell side reversed)",
    "plume_brain_relay": "Brain steers by smell, two-antennae relay weakened (diagnostic)",
    "plume_brain_relay_control": "Same weakening, both antennae smell the same",
}
DURATION_S = 3.0


def setting_of(config: dict) -> str | None:
    if config.get("navigation") == "plume":
        if config.get("max_duration_s") != 6.0:  # smoke tests are shorter
            return None
        if config.get("drop_one_sided"):
            if (
                config.get("wind_sense_hz")
                or config.get("steer_lean")
                or config.get("same_odor_both_antennae")
            ):
                return None
            swapped = config.get("swap_antennae")
            return "plume_brain_twosided_swapped" if swapped else "plume_brain_twosided"
        if config.get("relay_junction_scale", 1.0) != 1.0:
            if config.get("wind_sense_hz") or config.get("steer_lean"):
                return None
            same = config.get("same_odor_both_antennae")
            return "plume_brain_relay_control" if same else "plume_brain_relay"
        if config.get("wind_sense_hz"):
            if config.get("clamp_receptors") or config.get("same_odor_both_antennae"):
                return None
            if config.get("steer_lean") == 0.0343:
                return "plume_brain_wind_lean"
            return None if config.get("steer_lean") else "plume_brain_wind"
        return "plume_brain_control" if config.get("same_odor_both_antennae") else "plume_brain"
    if config.get("navigation") == "wind":
        return "wind_brain" if config.get("steering") == "brain" else "wind_body"
    if config.get("steering") != "brain":
        return "handmade"
    if config.get("max_duration_s") == 6.0 and config.get("dust_encoding") == "constant":
        eon = config.get("odor_cloud_radius_mm") and config.get("brain_balance")
        both = "both" in config.get("groom_circuit", "")
        turn = (config.get("steer_scale_hz"), config.get("steer_tau_s")) == (20.0, 0.3)
        if not (eon and both and turn):
            return None
        return "eon_6s_lean" if config.get("steer_lean") == 0.26 else "eon_6s"
    if config.get("max_duration_s") != DURATION_S:
        return None
    lobe = config.get("antennal_lobe", "source") != "source"
    six = "vinegar6" in config.get("circuit", "")
    senses = config.get("senses", ["smell"])
    if config.get("odor_cloud_radius_mm"):
        # Eon-style scene: smell cloud, dust, taste; turn setting C (scale 20 Hz, 0.3 s).
        if not (lobe and six and config.get("dust_times_s")):
            return None
        if (config.get("steer_scale_hz"), config.get("steer_tau_s")) != (20.0, 0.3):
            return None
        if not config.get("brain_balance"):
            return "eon_original"
        return "eon_balanced" if "both" in config.get("groom_circuit", "") else None
    if lobe or six:
        return "calibrated" if lobe and six and senses == ["smell"] else None
    if not config.get("brain_balance") and config.get("ipsi_boost", 1.0) == 1.0:
        return "original" if senses == ["smell"] else None
    if config.get("brain_balance") and config.get("ipsi_boost") == 1.4:
        return "balanced" if senses == ["smell"] else "allsenses"
    return None


def path_of(folder: Path, duration_s: float = DURATION_S) -> np.ndarray:
    """(time s, x mm, y mm) rows up to ``duration_s``."""
    if (folder / "replay.npz").exists():
        trail = np.load(folder / "replay.npz")["trail"]
    else:
        rows = [json.loads(line) for line in (folder / "trace.jsonl").open(encoding="utf-8")]
        trail = np.array([[r["time_s"], *r["position_mm"][:2]] for r in rows])
    return trail[trail[:, 0] <= duration_s + 1e-9]


def run_stamp(folder: Path) -> str | None:
    """UTC start stamp at the end of a run folder's name, e.g. 20261125T084912Z, as
    20261125T084912 (None if the name has none)."""
    stamp = folder.name.rsplit("-", 1)[-1]
    return stamp[:-1] if re.fullmatch(r"\d{8}T\d{6}Z", stamp) else None


def stamp_bound(after: str) -> str:
    """'20261125T0845Z' or '20261125T0845' -> '20261125T084500' (seconds filled with 0)."""
    bound = after.rstrip("Z")
    if not re.fullmatch(r"\d{8}(T\d{0,6})?", bound):
        raise ValueError(f"--after must look like 20261125T0845Z, not {after!r}")
    return (bound if "T" in bound else bound + "T").ljust(15, "0")


def collect(runs_dir: Path, after: str | None = None) -> dict:
    groups: dict = {}
    bound = stamp_bound(after) if after else None
    for folder in sorted(runs_dir.glob("watch-food-*")):
        if bound and (run_stamp(folder) or "") < bound:
            continue
        manifest = folder / "manifest.json"
        if not manifest.exists() or not (folder / "metrics.json").exists():
            continue
        man = json.loads(manifest.read_text("utf-8"))
        if man.get("status") != "complete":
            continue
        config = man["config"]
        setting = setting_of(config)
        if setting is None:
            continue
        side = "left" if config["foods_mm"][0][1] > 0 else "right"
        seed = config.get("seed", 0)
        has_replay = (folder / "replay.npz").exists()
        slot = groups.setdefault(setting, {}).setdefault(side, {})
        if seed in slot and (slot[seed]["has_replay"] or not has_replay):
            continue
        metrics = json.loads((folder / "metrics.json").read_text("utf-8"))
        duration = max(DURATION_S, float(config.get("max_duration_s", DURATION_S)))
        found = [e for e in metrics.get("found_events", []) if e["time_s"] <= duration]
        slot[seed] = {
            "run": folder.name,
            "path": path_of(folder, duration),
            "foods_mm": np.array(config["foods_mm"]),
            "found_first": any(e["food"] == 0 for e in found),
            "cloud_mm": config.get("odor_cloud_radius_mm"),
            "wind": config.get("navigation") in ("wind", "plume"),
            "has_replay": has_replay,
        }
    return groups


def counts(runs: dict) -> tuple[int, int, int]:
    """(runs, runs ending on the food's side, runs that reached the first food)."""
    n = on_side = found = 0
    for side, by_seed in runs.items():
        for run in by_seed.values():
            n += 1
            y = run["path"][-1, 2]
            on_side += (y > 0) == (side == "left")
            found += run["found_first"]
    return n, int(on_side), int(found)


def setup_axes(groups: dict, title: str | None = None):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    shown = [s for s in SETTINGS if s in groups]
    ncols = 2 if len(shown) == 4 else min(3, len(shown))
    nrows = -(-len(shown) // ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(5.2 * ncols, 5.0 * nrows), squeeze=False)
    for ax in axes.flat[len(shown) :]:
        ax.axis("off")
    for ax, setting in zip(axes.flat, shown, strict=False):
        runs = groups[setting]
        n, _, found = counts(runs)
        for side, by_seed in runs.items():
            if not by_seed:
                continue
            first = next(iter(by_seed.values()))
            foods = first["foods_mm"]
            color = SIDE_COLOR[side]
            if first["cloud_mm"]:
                ax.add_patch(  # only the first food smells until it is eaten
                    plt.Circle(
                        tuple(foods[0]), first["cloud_mm"], color="#e0b000", alpha=0.15, lw=0
                    )
                )
            ax.scatter(
                foods[:, 0],
                foods[:, 1],
                s=110,
                marker="s",
                facecolor="none",
                edgecolor=color,
                lw=1.6,
            )
            ax.scatter(
                *foods[0],
                s=110,
                marker="s",
                color=color,
                alpha=0.35,
                label=f"food {side}: {len(by_seed)} runs",
            )
            if first["wind"]:
                # wind blows from the first food toward the start; arrow drawn upwind of it
                down = -foods[0] / np.linalg.norm(foods[0])
                tail = foods[0] - down * 11.0
                ax.annotate(
                    "wind",
                    xy=tuple(foods[0] - down * 2.5),
                    xytext=tuple(tail),
                    color="#555",
                    fontsize=8,
                    ha="center",
                    va="center",
                    arrowprops={"arrowstyle": "-|>", "color": "#555", "lw": 1.4},
                    zorder=5,
                )
        ax.plot(0, 0, "k^", ms=7)
        ax.axhline(0, color="#999", lw=0.8, ls="--")
        # wind runs stay near the food: zoom in; the other settings share one wide view
        min_x, min_y = (28, 18) if setting.startswith(("wind", "plume")) else (42, 36)
        reach = max(float(r["path"][:, 1].max()) for g in runs.values() for r in g.values())
        ax.set_xlim(-3, max(min_x, reach + 3))
        side_reach = max(
            float(abs(r["path"][:, 2]).max()) for g in runs.values() for r in g.values()
        )
        ax.set_ylim(-max(min_y, side_reach + 3), max(min_y, side_reach + 3))
        ax.set_aspect("equal")
        ax.grid(alpha=0.2)
        ax.set_title(
            f"{SETTINGS[setting]}\nreached the first food in {found} of {n} runs",
            fontsize=10,
        )
        ax.set_xlabel("forward (mm)")
        ax.set_ylabel("sideways (mm, + = left)")
        ax.legend(loc="lower left", fontsize=8, frameon=False)
    fig.suptitle(
        title
        or "Every finished 3 s food-search run, seen from above (filled square = first food; "
        "none picked)",
        fontsize=11,
    )
    fig.tight_layout()
    return fig, plt, list(zip(axes.flat, shown, strict=False))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, default=ROOT / "runs")
    parser.add_argument("--plot", type=Path)
    parser.add_argument("--video", type=Path, help="animated MP4, fly time at 1/3 speed")
    parser.add_argument("--groups", nargs="+", choices=list(SETTINGS), help="only these")
    parser.add_argument("--title", help="figure title")
    parser.add_argument(
        "--after", help="only runs started at or after this UTC stamp, e.g. 20261125T0840Z"
    )
    parser.add_argument("--seeds", type=int, nargs="+", help="only these seeds (fair comparison)")
    args = parser.parse_args()
    groups = collect(args.runs, args.after)
    if args.seeds:
        groups = {
            s: {side: {k: v for k, v in by.items() if k in args.seeds} for side, by in g.items()}
            for s, g in groups.items()
        }
    if args.groups:
        groups = {s: g for s, g in groups.items() if s in args.groups}
    print(
        json.dumps(
            {
                SETTINGS[s]: {
                    side: [r["run"] for r in by_seed.values()] for side, by_seed in g.items()
                }
                | dict(zip(("runs", "on_food_side", "found_first"), counts(g), strict=True))
                for s, g in groups.items()
            },
            indent=1,
        )
    )
    if args.plot:
        fig, plt, panels = setup_axes(groups, args.title)
        for ax, setting in panels:
            for side, by_seed in groups[setting].items():
                for run in by_seed.values():
                    p = run["path"]
                    ax.plot(p[:, 1], p[:, 2], color=SIDE_COLOR[side], lw=1.1, alpha=0.75)
                    ax.plot(p[-1, 1], p[-1, 2], "o", color=SIDE_COLOR[side], ms=3.5)
        args.plot.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(args.plot, dpi=120)
        plt.close(fig)
    if args.video:
        import imageio_ffmpeg
        from matplotlib import animation

        fig, plt, panels = setup_axes(groups, args.title)
        plt.rcParams["animation.ffmpeg_path"] = imageio_ffmpeg.get_ffmpeg_exe()
        artists = []
        for ax, setting in panels:
            for side, by_seed in groups[setting].items():
                for run in by_seed.values():
                    (line,) = ax.plot([], [], color=SIDE_COLOR[side], lw=1.1, alpha=0.8)
                    (dot,) = ax.plot([], [], "o", color=SIDE_COLOR[side], ms=4)
                    artists.append((run["path"], line, dot))
        clock = fig.text(0.99, 0.005, "", ha="right", va="bottom", fontsize=10)
        fps, slow = 20, 3
        longest = max(
            float(r["path"][-1, 0]) for g in groups.values() for s in g.values() for r in s.values()
        )
        frames = int(longest * slow * fps) + 1

        def draw(i):
            t = i / (fps * slow)
            for p, line, dot in artists:
                k = np.searchsorted(p[:, 0], t, side="right")
                line.set_data(p[:k, 1], p[:k, 2])
                dot.set_data(p[max(k - 1, 0) : k, 1], p[max(k - 1, 0) : k, 2])
            clock.set_text(f"fly time {t:.2f} s (shown at 1/{slow} speed)")
            return []

        anim = animation.FuncAnimation(fig, draw, frames=frames, blit=False)
        args.video.parent.mkdir(parents=True, exist_ok=True)
        anim.save(args.video, writer=animation.FFMpegWriter(fps=fps, bitrate=2400), dpi=100)
        plt.close(fig)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
