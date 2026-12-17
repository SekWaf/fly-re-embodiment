#!/usr/bin/env python3
"""Score docs/tracks/missing-cb0683-PLAN.md: runs/cb0683/{baseline,off}/trials.json."""
import json, sys
from pathlib import Path
import numpy as np

def load(f):
    rows = json.loads((Path(f) / "trials.json").read_text(encoding="utf-8"))["rows"]
    seeds = sorted({r["seed"] for r in rows})
    def arr(arm, key):
        by = {r["seed"]: r for r in rows if r["arm"] == arm}
        return np.array([by[s][key] for s in seeds], dtype=float)
    return arr

root = Path(sys.argv[1] if len(sys.argv) > 1 else "runs/cb0683")
out = {}
for name in ("baseline", "off"):
    a = load(root / name)
    lean = (a("both", "DNa02_left") - a("both", "DNa02_right")) - (a("none", "DNa02_left") - a("none", "DNa02_right"))
    lresp = a("left", "DNa02_left") - a("none", "DNa02_left")
    rresp = a("right", "DNa02_right") - a("none", "DNa02_right")
    relay = {arm: (a(arm, "relay_DM1_VA2_left") + a(arm, "relay_DM1_VA2_right")).mean() for arm in ("none", "left", "right", "both")}
    out[name] = dict(lean=lean, total=(a("both", "DNa02_left") + a("both", "DNa02_right")).mean(),
                     both_lr=(a("both", "DNa02_left").mean(), a("both", "DNa02_right").mean()),
                     lresp=lresp.mean(), rresp=rresp.mean(), relay=relay)
b, o = out["baseline"], out["off"]
fall = b["lean"].mean() - o["lean"].mean()
welch = np.sqrt(b["lean"].var(ddof=1) / 16 + o["lean"].var(ddof=1) / 16)
r1 = fall >= 0.5 * b["lean"].mean() and fall > 2 * welch and o["total"] >= 0.3 * b["total"]
gap_b, gap_o = b["lresp"] - b["rresp"], o["lresp"] - o["rresp"]
r2 = abs(gap_o) < 0.5 * abs(gap_b)
r3 = all(abs(o["relay"][k] / b["relay"][k] - 1) <= 0.2 for k in ("left", "right", "both"))
res = {
    "baseline": {"lean": b["lean"].mean(), "both_left_right": b["both_lr"], "left_only_left_resp": b["lresp"], "right_only_right_resp": b["rresp"]},
    "cb0683_off": {"lean": o["lean"].mean(), "both_left_right": o["both_lr"], "left_only_left_resp": o["lresp"], "right_only_right_resp": o["rresp"]},
    "fall": fall, "welch_se": welch, "total_ratio": o["total"] / b["total"],
    "relay_ratio": {k: o["relay"][k] / b["relay"][k] for k in ("left", "right", "both")},
    "rule1_lean_removed": bool(r1), "rule2_mirror": bool(r2), "rule3_smell_arrives": bool(r3),
}
print(json.dumps(res, indent=1, default=float))
(root / "summary.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
