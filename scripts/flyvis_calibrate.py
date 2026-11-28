#!/usr/bin/env python3
"""Set one gain per FlyVis cell type from FlyVis's own response range (not from behaviour).

Pre-registered rule (runs/vision/PLAN.md): for every cell type, ``rest`` = its activity after
one second of uniform grey; ``p99`` = the 99th percentile of |activity - rest| over all its
columns and all frames of the reference stimuli (white and black flashes, light and dark edges
in 6 directions at 40 deg/s; fly_reembodiment.vision_stimuli.reference_movies). Poisson rate =
clip(tonic + gain * (activity - rest), 0, ceiling) with gain = (ceiling_response - tonic) / p99,
tonic = 20 Hz (the L1-L3 rate of our spiking model at rest, docs/FOOD_SEEKING.md steps 16-17: a
model number, not a fly measurement), response ceiling 80 Hz, hard ceiling 100 Hz. Cell types
with p99 < 1e-3 get gain 0 (they stay at the tonic rate). All hand-made.

Run in the FlyVis environment (needs torch):

    PYTHONPATH=src .venv-flyvis/Scripts/python.exe scripts/flyvis_calibrate.py
"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fly_reembodiment.flyvis_worker import FlyVisEngine
from fly_reembodiment.vision_stimuli import reference_movies, site_degrees

TONIC_HZ, RESPONSE_HZ, CEILING_HZ = 20.0, 80.0, 100.0


def main() -> int:
    engine = FlyVisEngine(threads=4)
    xy = site_degrees(engine.input_u, engine.input_v)
    rest = engine.rest_activity()
    types = sorted(set(engine.node_type))
    samples = {t: [] for t in types}
    movies = reference_movies(xy, dt=engine.dt)
    for name, movie in movies.items():
        activity = engine.run_movie(movie)  # (frames, nodes)
        delta = np.abs(activity - rest[None, :])
        for t in types:
            m = engine.node_type == t
            samples[t].append(delta[:, m][::2].ravel())
        print(name, activity.shape, flush=True)
    out = {
        "description": "per-cell-type rest activity and gain of the FlyVis-to-Poisson map",
        "rule": __doc__,
        "model": "flow/0000/000",
        "tonic_hz": TONIC_HZ,
        "response_hz": RESPONSE_HZ,
        "ceiling_hz": CEILING_HZ,
        "reference_movies": list(movies),
        "types": {},
    }
    for t in types:
        p99 = float(np.percentile(np.concatenate(samples[t]), 99))
        rest_t = float(rest[engine.node_type == t].mean())
        gain = (RESPONSE_HZ - TONIC_HZ) / p99 if p99 >= 1e-3 else 0.0
        out["types"][t] = {"rest": rest_t, "p99_abs_change": p99, "gain_hz_per_unit": gain}
    path = ROOT / "configs/circuits/flyvis_gains_v783.json"
    path.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    for t, v in out["types"].items():
        print(
            f"{t:8s} rest {v['rest']:+.3f} p99 {v['p99_abs_change']:.3f} gain {v['gain_hz_per_unit']:.1f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
