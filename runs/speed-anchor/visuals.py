"""Build the path panel and a headless pose replay from completed Stage C traces."""

import argparse
import json
import math
from pathlib import Path
from statistics import median

from body_curve import body_for
from support import RESULTS, load_json, write_json
from walk import ARMS, BEARINGS, SEEDS, pilot, trials


def read_rows(folder):
    return [json.loads(line) for line in (folder / "trace.jsonl").read_bytes().splitlines()]


def plot_paths(root, saved):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle

    fig, axes = plt.subplots(len(ARMS), len(BEARINGS), figsize=(13, 9), layout="constrained")
    bound = max(14, math.ceil(max(abs(value) for rows in saved.values() for row in rows
                                 for value in row["position_mm"][:2]) + 1))
    for i, arm in enumerate(ARMS):
        for j, bearing in enumerate(BEARINGS):
            ax = axes[i, j]
            for seed in SEEDS:
                rows = saved[arm, seed, bearing]
                path = [pilot.START_XY, *[row["position_mm"][:2] for row in rows]]
                xs, ys = zip(*path)
                ax.plot(xs, ys, label=str(seed), linewidth=1.1)
                ax.scatter(xs[-1], ys[-1], s=12, color=ax.lines[-1].get_color())
            ax.add_patch(Circle(rows[0]["food_mm"], 1.5, facecolor="#e9bd4d", alpha=0.6))
            ax.scatter(*pilot.START_XY, marker="+", color="#1e2428")
            ax.set(title=f"{arm} / {bearing}", xlim=(-bound, bound), ylim=(-bound, bound), aspect="equal")
    axes[0, -1].legend(title="Seed", loc="upper right", fontsize=7)
    fig.supxlabel("World x (mm)")
    fig.supylabel("World y (mm)")
    fig.savefig(root / "paths.png", dpi=150)
    plt.close(fig)


def contact_indices(rows, config):
    candidates = []
    for index, row in enumerate(rows):
        if row["labellum_on_sugar"]:
            if (row["labellum_distance_mm"] > config["food_radius_mm"] + 0.0005 or
                    row["labellum_height_mm"] > config["proboscis_touch_height_mm"] + 0.0005):
                raise ValueError("Logged labellum contact disagrees with its input-frame geometry")
            candidates.append(index)
    return candidates


def render_clip(folder, rows, output):
    import imageio.v2 as imageio
    import mujoco
    import numpy as np
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.patches import Circle

    config = load_json(folder / "manifest.json")["config"]
    seed = config["seed"]
    food = np.asarray(rows[0]["food_mm"])
    contacts = set(contact_indices(rows, config))
    fig = Figure(figsize=(8, 5), dpi=96, layout="constrained")
    canvas = FigureCanvasAgg(fig)
    ax = fig.subplots()
    ax.set_aspect("equal")
    ax.set(xlabel="World x (mm)", ylabel="World y (mm)")
    ax.add_patch(Circle(food, config["food_radius_mm"], facecolor="#e9bd4d", alpha=0.7))
    travel, = ax.plot([], [], color="#198372", linewidth=1.2, alpha=0.65)
    body_line, = ax.plot([], [], "o-", color="#1e2428", linewidth=4, markersize=4)
    limb_lines = [ax.plot([], [], "o-", color="#4d6168", linewidth=1.2, markersize=2.7)[0]
                  for _ in range(6)]
    tip_dot, = ax.plot([], [], "o", color="#a33f18", markersize=4)
    legend = ax.text(0.02, 0.98, "", transform=ax.transAxes, va="top")
    path = [pilot.START_XY]
    tracked_pose = []
    with body_for(seed, None) as body, imageio.get_writer(output, fps=25, codec="libx264") as writer:
        model, data = body.sim.mj_model, body.sim.mj_data
        # Use the previous window's pose for the current input-time contact. The
        # first window uses the untouched body pose. Include the final end pose.
        poses = [data.qpos.copy(), *[row["body_qpos"] for row in rows]]
        for index, pose in enumerate(poses):
            data.qpos[:] = pose
            mujoco.mj_kinematics(model, data)
            thorax = np.asarray(body.observe().position_mm[:2])
            head = np.asarray(body.head_centre_mm()[:2])
            feet = body.feet_mm()[:, :2]
            tip = body.labellum_tip_mm()
            tracked_pose.append(np.concatenate((thorax, feet.ravel(), tip)))
            path.append(thorax)
            travel.set_data(*zip(*path))
            body_line.set_data(*zip(thorax, head))
            for line, foot in zip(limb_lines, feet, strict=True):
                line.set_data(*zip(thorax, foot))
            tip_dot.set_data([tip[0]], [tip[1]])
            tip_dot.set_color("#c42d21" if index in contacts else "#203fb0")
            lower = np.minimum(thorax - 4, food - 2)
            upper = np.maximum(thorax + 4, food + 2)
            ax.set(xlim=(lower[0], upper[0]), ylim=(lower[1], upper[1]))
            time_s = index * config["coupling_s"]
            contact_text = " | recorded sugar contact" if index in contacts else ""
            legend.set_text(f"{time_s:.2f} s | labellum height {tip[2]:.2f} mm{contact_text}")
            canvas.draw()
            writer.append_data(np.asarray(canvas.buffer_rgba())[:, :, :3].copy())
    changed = sum(not np.array_equal(a, b) for a, b in zip(tracked_pose, tracked_pose[1:]))
    if changed == 0:
        raise ValueError("Pose replay contains no measured body or limb motion")
    return {"frames": len(poses), "pose_changes": changed, "contact_frame_indices": sorted(contacts),
            "playback_speed": 0.5}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", type=Path, help="replay an existing smoke without rerunning it")
    args = parser.parse_args()
    if args.smoke:
        folder = args.smoke.resolve()
        if load_json(folder / "complete.json")["kind"] != "SMOKE":
            parser.error("--smoke requires a completed smoke trial")
        summary = render_clip(folder, read_rows(folder), folder / "pose-smoke.mp4")
        write_json(folder / "pose-smoke.json", summary)
        return
    root = RESULTS / "walk"
    report = load_json(root / "score.json")
    if report["verdict"] == "INVALID":
        raise ValueError("Visuals require a complete and validated 48-trial score")
    saved = {key: read_rows(root / pilot.trial_name(*key)) for key in trials()}
    plot_paths(root, saved)
    active = {}
    contacts = {}
    for key, rows in saved.items():
        name = pilot.trial_name(*key)
        config = load_json(root / name / "manifest.json")["config"]
        contacts[name] = contact_indices(rows, config)
        if key[0] == "active":
            food = rows[0]["food_mm"]
            active[name] = math.dist(pilot.START_XY, food) - math.dist(rows[-1]["position_mm"][:2], food)
    center = median(active.values())
    name = min(active, key=lambda trial: (abs(active[trial] - center), trial))
    clip = render_clip(root / name, read_rows(root / name), root / "median-active.mp4")
    write_json(root / "visual-review.json", {"median_active_trial": name, "radial_progress_mm": active[name],
                                            "clip": clip, "contact_frames_by_trial": contacts})


if __name__ == "__main__":
    main()
