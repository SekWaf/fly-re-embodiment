"""Descriptive conditional kinematics only; python -I turns.py."""

import json
import os
from pathlib import Path

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"
import numpy as np
from scipy.io import loadmat


def read(file):
    m = loadmat(file, squeeze_me=True, variable_names=["ball_SR", "ephys_SR", "fwd", "yaw", "stim"])
    bsr, sr = int(m["ball_SR"]), int(m["ephys_SR"])
    assert bsr % 5 == 0
    n = min(len(m["fwd"]) // bsr, len(m["stim"]) // sr)
    stim = np.bincount(np.flatnonzero(m["stim"]) // sr, minlength=n)[:n] > 0
    clean = np.repeat(np.convolve(stim, np.ones(7), mode="same") == 0, 5)
    f, y = [m[k][: n * bsr].reshape(-1, bsr // 5).mean(1) for k in ["fwd", "yaw"]]
    walk = clean & (f > 1) & np.isfinite(y)
    out = {}
    for label, mask in [("abs", walk), ("positive", walk & (y > 0)), ("negative", walk & (y < 0))]:
        threshold = np.quantile(abs(y[mask]), 0.9)
        high = mask & (abs(y) >= threshold)
        out[label] = {
            "n": int(mask.sum()),
            "yaw50": float(np.median(abs(y[mask]))),
            "yaw90": float(threshold),
            "speed": float(f[mask].mean()),
            "high_speed": float(f[high].mean()),
        }
    return out


root = Path.home() / ".cache/fly-reembodiment/data/rayshubskiy-2025"
rows = {s: read(root / f"dna02_{s}.mat") for s in range(11634643, 11634648)}
for key in ["abs", "positive", "negative"]:
    X = np.array(
        [[r[key][k] for k in ["yaw50", "yaw90", "speed", "high_speed"]] for r in rows.values()]
    )
    print(
        key,
        "n=5 mean +/- sample SD, |yaw|50,90 then forward all,top decile",
        X.mean(0),
        X.std(0, ddof=1),
    )
Path(__file__).with_suffix(".json").write_text(json.dumps(rows, indent=1))
