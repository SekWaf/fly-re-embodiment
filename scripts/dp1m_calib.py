"""Read runs/dp1m-calib/*: evoked DP1m firing per receptor cell, own side, one-sided smell."""
import json, sys
from pathlib import Path
import numpy as np
root = Path(sys.argv[1] if len(sys.argv) > 1 else "runs/dp1m-calib")
for d in sorted(p for p in root.iterdir() if p.is_dir() and (p / "trials.json").exists()):
    j = json.loads((d / "trials.json").read_text(encoding="utf-8"))
    rows, n = j["rows"], j["sizes"]["receptor_DP1m"]
    def ev(side):
        on = np.array([r[f"receptor_DP1m_{side}"] for r in rows if r["arm"] == side], float)
        off = np.array([r[f"receptor_DP1m_{side}"] for r in rows if r["arm"] == "none"], float)
        return (on - off).mean() / n[side], off.mean() / n[side]
    cb = {s: np.mean([r[f"CB0683_{s}"] for r in rows if r["arm"] == s]) for s in ("left", "right")}
    (el, rl), (er, rr) = ev("left"), ev("right")
    print(f"{d.name:10s} DP1m evoked/cell L {el:5.1f} R {er:5.1f} (rest L {rl:4.1f} R {rr:4.1f})  "
          f"CB0683 own-side L {cb['left']:5.1f} R {cb['right']:5.1f}  sizes {n} CB {j['sizes']['CB0683']}")
