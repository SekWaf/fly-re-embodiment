#!/usr/bin/env python3
"""Close-up stills of the fly's mouth and the sugar, from a saved watch_fly food run, for checking
by eye whether the labellum really touches the sugar. Side views at floor level, with the sugar
patch drawn as a thin yellow disk (drawing only).

    uv run --frozen python -I scripts/mouth_closeup.py runs/watch-food-brain-... OUT.png 6.0 [6.5 ...]
"""

import json
import sys
from pathlib import Path

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fly_reembodiment.physics import FlyGymBody


def main(folder: str, out: str, *times: str) -> int:
    saved = np.load(Path(folder) / "replay.npz")
    config = json.loads(str(saved["config"]))
    rows = [json.loads(x) for x in (Path(folder) / "trace.jsonl").open()]
    radius = float(config.get("food_radius_mm", 0.8))
    tiles = []
    font = ImageFont.truetype("arial.ttf", 18)
    with FlyGymBody(
        seed=config["seed"],
        proboscis=bool(config.get("proboscis")),
        anatomical_hinge=bool(config.get("proboscis_anatomical_hinge")),
    ) as body:
        m, d = body.sim.mj_model, body.sim.mj_data
        r = mujoco.Renderer(m, 520, 520)
        for ts in times:
            t = float(ts)
            k = int(np.argmin(np.abs(saved["times"] - t)))
            d.qpos[:] = saved["qpos"][k]
            mujoco.mj_forward(m, d)
            row = min(rows, key=lambda x: abs(x["input_time_s"] - t))
            fx, fy = row["food_mm"]
            tip = body.labellum_tip_mm()
            yaw = row["yaw_rad"]
            for side in (130.0, -130.0):  # in front of the fly, to either side
                cam = mujoco.MjvCamera()
                cam.lookat[:] = tip + np.array([0.0, 0.0, 0.15])
                cam.distance, cam.elevation = 1.5, -3.0
                cam.azimuth = np.degrees(yaw) + side
                r.update_scene(d, camera=cam)
                s = r.scene
                if s.ngeom < s.maxgeom:
                    g = s.geoms[s.ngeom]
                    mujoco.mjv_initGeom(
                        g,
                        mujoco.mjtGeom.mjGEOM_CYLINDER,
                        np.array([radius, 0.004, 0.0]),
                        np.array([fx, fy, 0.004]),
                        np.eye(3).ravel(),
                        np.array([1.0, 0.85, 0.1, 0.9], dtype=np.float32),
                    )
                    s.ngeom += 1
                img = Image.fromarray(r.render().copy())
                dr = ImageDraw.Draw(img)
                dr.rectangle((0, 0, 520, 52), fill="white")
                dr.text(
                    (6, 4),
                    f"{t:.2f} s: mouth tip {tip[2]:.2f} mm above the floor",
                    fill="black",
                    font=font,
                )
                dr.text(
                    (6, 28),
                    f"{np.hypot(tip[0] - fx, tip[1] - fy):.2f} mm from the sugar centre (edge {radius:g})",
                    fill="black",
                    font=font,
                )
                tiles.append(img)
        r.close()
    cols = 2
    rows_n = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 520, rows_n * 520), "white")
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % cols) * 520, (i // cols) * 520))
    sheet.save(out)
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
