#!/usr/bin/env python3
"""Render what both compound eyes see with the food blob ahead-left or ahead-right.

The fly stands at the origin facing +x (FlyGym, headless); the food mark is a yellow blob
(radius --radius mm) at (--ahead, +/- --aside) mm. Saves views.npz with keys "left" and
"right" (food side), each (2 eyes, 721 ommatidia, 2 channels), plus "none", and a picture.

    uv run --frozen python scripts/render_eye_views.py --output runs/sight-lamina
"""

import argparse
import json
from pathlib import Path

import numpy as np


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ahead", type=float, default=6.0)
    parser.add_argument("--aside", type=float, default=2.0)
    parser.add_argument("--radius", type=float, default=0.8)
    args = parser.parse_args()
    from fly_reembodiment.physics import FlyGymBody

    marks = [(args.ahead, args.aside, args.radius), (args.ahead, -args.aside, args.radius)]
    with FlyGymBody(seed=0, vision=True, food_marks=marks) as body:
        views = {}
        for key, index in (("none", None), ("left", 0), ("right", 1)):
            body.show_food(index)
            views[key] = np.asarray(body.ommatidia(), dtype=np.float32)
    args.output.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.output / "views.npz", **views)
    summary = {}
    for key in ("left", "right"):
        changed = np.abs(views[key] - views["none"]).max(axis=2) > 0.05
        summary[key] = {
            "ommatidia_changed_left_eye": int(changed[0].sum()),
            "ommatidia_changed_right_eye": int(changed[1].sum()),
            "eye_mean_brightness": views[key].max(axis=2).mean(axis=1).round(4).tolist(),
        }
    (args.output / "views.json").write_text(
        json.dumps({"food_mm": marks, "views": summary}, indent=1), "utf-8"
    )
    _picture(views, args.output / "views.png")
    print(json.dumps(summary, indent=1))
    return 0


def _picture(views: dict, path: Path) -> None:
    import flygym
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    id_map = np.load(
        Path(flygym.__file__).parent.parent
        / "flygym/assets/model/neuromechfly/vision/ommatidia_id_map.npy"
    )
    fig, axes = plt.subplots(2, 2, figsize=(7, 6))
    for r, key in enumerate(("left", "right")):
        b = views[key].max(axis=2)
        for c, eye in enumerate(("left eye", "right eye")):
            img = np.where(id_map > 0, b[c][np.maximum(id_map.astype(int) - 1, 0)], np.nan)
            ax = axes[r, c]
            ax.imshow(img, cmap="gray", vmin=0, vmax=1)
            ax.set_title(f"food ahead-{key}: {eye}", fontsize=9)
            ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    raise SystemExit(main())
