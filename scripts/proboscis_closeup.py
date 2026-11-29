#!/usr/bin/env python3
"""Offscreen close-up video of the proboscis in a finished watch_fly food run (no window).

Poses a proboscis body with the saved joint positions of ``runs/watch-.../replay.npz`` and
renders a camera that follows the labellum tip from the side, with the food patch drawn. Text:
time, the brain's proboscis extension, the eat decision and the proboscis motor-neuron spikes
(from the run's trace.jsonl).

    uv run --frozen python scripts/proboscis_closeup.py runs/watch-... out.mp4 [--from 1.0 --to 2.4]
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--from", dest="start", type=float, default=0.0)
    parser.add_argument("--to", dest="stop", type=float, default=None)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--slow", type=float, default=0.25, help="playback speed (1 = real time)")
    parser.add_argument("--distance", type=float, default=2.6, help="camera distance, mm")
    parser.add_argument("--size", type=int, nargs=2, default=(640, 480))
    args = parser.parse_args()

    import imageio.v2 as imageio
    import mujoco
    from PIL import Image, ImageDraw, ImageFont

    from fly_reembodiment.foraging import FoodPatch
    from fly_reembodiment.physics import FlyGymBody

    saved = np.load(args.folder / "replay.npz")
    config = json.loads(str(saved["config"]))
    times, qpos = saved["times"], saved["qpos"]
    rows = [json.loads(x) for x in (args.folder / "trace.jsonl").open(encoding="utf-8")]
    row_t = np.array([r["input_time_s"] for r in rows])
    fx, fy = config["foods_mm"][0]
    radius = FoodPatch(fx, fy).radius_mm
    stop = args.stop if args.stop is not None else float(times[-1])
    width, height = args.size
    font = ImageFont.load_default(size=16)
    with FlyGymBody(
        seed=config["seed"],
        render=False,
        food_marks=[(fx, fy, radius)],
        proboscis=bool(config.get("proboscis")),
    ) as body:
        model, data = body.sim.mj_model, body.sim.mj_data
        if data.qpos.size != qpos.shape[1]:
            raise SystemExit("saved poses do not fit this body (was the run made with proboscis?)")
        body.show_food(0)
        # make the (normally eye-only) food disc visible and opaque to this camera
        option = mujoco.MjvOption()
        option.geomgroup[:] = 1
        renderer = mujoco.Renderer(model, height=height, width=width)
        cam = mujoco.MjvCamera()
        cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        cam.distance, cam.azimuth, cam.elevation = args.distance, 90.0, -8.0
        step = args.slow / args.fps  # simulated seconds per video frame
        lookat = None
        with imageio.get_writer(str(args.out), fps=args.fps, codec="libx264") as writer:
            for t in np.arange(args.start, stop, step):
                k = int(np.clip(np.searchsorted(times, t), 0, len(times) - 1))
                data.qpos[:] = qpos[k]
                mujoco.mj_forward(model, data)
                tip = body.labellum_tip_mm()
                lookat = tip if lookat is None else 0.85 * lookat + 0.15 * tip
                cam.lookat[:] = lookat
                renderer.update_scene(data, camera=cam, scene_option=option)
                frame = renderer.render()
                r = rows[
                    int(np.clip(np.searchsorted(row_t, t, side="right") - 1, 0, len(rows) - 1))
                ]
                img = Image.fromarray(frame)
                draw = ImageDraw.Draw(img)
                lines = [
                    f"t = {t:.2f} s  (playback {args.slow:g}x)",
                    f"proboscis extension {r.get('proboscis_extension', 0.0):.2f}",
                    f"labellum on sugar: {r.get('labellum_on_food')}   tip height {r.get('labellum_height_mm', 0):.2f} mm",
                    f"proboscis motor neuron spikes / 0.2 s: {r.get('feeding_window_spikes', 0)}",
                    f"brain says eat: {r.get('eat_signal')}",
                ]
                for i, text in enumerate(lines):
                    draw.text((10, 8 + 24 * i), text, fill="black", font=font)
                writer.append_data(np.asarray(img))
        renderer.close()
    print(json.dumps({"event": "video", "path": str(args.out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
