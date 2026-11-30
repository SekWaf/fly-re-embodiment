"""Ratios to the recorded drives: ground speed and absolute turning speed, per 20 ms step and
averaged over 0.1 s (about one stride), net over the whole 10 s."""

import glob
import json
from pathlib import Path

import numpy as np

DT = 0.02


def metrics(f):
    d = np.load(f)
    xy, yaw = d["xy"][25:], np.unwrap(d["yaw"][25:])
    step_v = np.mean(np.hypot(*np.diff(xy, axis=0).T)) / DT
    step_w = np.mean(np.abs(np.degrees(np.diff(yaw)))) / DT
    w5 = 5
    v5 = np.mean(np.hypot(*(xy[w5:] - xy[:-w5]).T)) / (w5 * DT)
    t5 = np.mean(np.abs(np.degrees(yaw[w5:] - yaw[:-w5]))) / (w5 * DT)
    return step_v, step_w, v5, t5


base = metrics("runs/tunnel/brake_calib2/knone_ktnone.npz")
print("recorded: step {:.2f} mm/s {:.0f} deg/s; 0.1 s {:.2f} mm/s {:.0f} deg/s".format(*base))
out = {"recorded": base, "candidates": []}
for f in sorted(glob.glob("runs/tunnel/brake_calib2/k0*.npz")):
    m = metrics(f)
    r = [round(a / b, 2) for a, b in zip(m, base)]
    name = f.split("\\")[-1].split("/")[-1][:-4]
    out["candidates"].append(
        {"name": name, "step_speed": r[0], "step_turn": r[1], "speed_0.1s": r[2], "turn_0.1s": r[3]}
    )
    print(name, "step speed {:.2f} turn {:.2f} | 0.1 s speed {:.2f} turn {:.2f}".format(*r))
Path("runs/tunnel/brake_calib2/summary.json").write_text(json.dumps(out, indent=1), "utf-8")
