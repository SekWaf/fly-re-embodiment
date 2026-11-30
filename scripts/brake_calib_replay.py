"""Body only, one candidate per process: replay food test 4 seed 990's off-sugar leg drives
(1-11 s) as recorded (k = none) or with common x k and difference x kt; save positions, headings.

    uv run --frozen python scripts/brake_calib_replay.py none none runs/tunnel/brake_calib2/knone_ktnone.npz
    uv run --frozen python scripts/brake_calib_replay.py 0.38 1.0 runs/tunnel/brake_calib2/k0.38_kt1.0.npz
    uv run --frozen python scripts/brake_calib_read.py
"""

import json
import sys

import numpy as np

from fly_reembodiment.physics import FlyGymBody

DT = 0.02
k, kt, out = sys.argv[1], sys.argv[2], sys.argv[3]
with open("runs/find-food/full4990/trace.jsonl", encoding="utf-8") as f:
    rows = [json.loads(x) for x in f]
drives = [tuple(r["drive"]) for r in rows[50:550]]
low = -0.4 * 0.43
with FlyGymBody(seed=3) as body:
    xy, yaw = [], []
    for d in drives:
        if k != "none":
            c, h = (d[0] + d[1]) / 2, (d[0] - d[1]) / 2
            d = tuple(
                min(1.5, max(low, v))
                for v in (float(k) * c + float(kt) * h, float(k) * c - float(kt) * h)
            )
        body.advance(DT, d)
        o = body.observe()
        xy.append(o.position_mm[:2])
        yaw.append(o.yaw_rad)
np.savez(out, xy=np.array(xy), yaw=np.array(yaw))
