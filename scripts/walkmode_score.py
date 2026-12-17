#!/usr/bin/env python3
"""Score docs/tracks/walkmode-wind-PLAN.md from runs/walkmode/w1, w2 (trials.json)."""
import json
import math
import sys
from pathlib import Path

import numpy as np

JO_SIZES = {"C_left": 46, "C_right": 22, "E_left": 157, "E_right": 110}
ACTIVE = {"left": ("C_left", "E_right"), "right": ("C_right", "E_left")}


def spread(x):
    x = np.asarray(x, float)
    return {"n": int(len(x)), "mean": float(x.mean()), "sd": float(x.std(ddof=1))}


def main(run=Path(sys.argv[1] if len(sys.argv) > 1 else "runs/walkmode")):
    workers = [json.loads((run / w / "trials.json").read_text()) for w in ("w1", "w2")]
    assert all(w["replicate_identical"] for w in workers), "repeat not identical"
    assert all(w["jo_sizes"] == JO_SIZES for w in workers), "JO sizes differ from the plan"
    dur = workers[0]["steps"] * workers[0]["dt_s"]
    rows = {(r["seed"], r["drive"], r["odor"], r["wind"]): r for w in workers for r in w["rows"]}
    seeds = sorted({k[0] for k in rows})
    assert len(seeds) == 8 and len(rows) == 96
    out = {"drive_hz": workers[0]["drive_hz"], "seeds": seeds, "yaw": {}, "H": {}, "input": {}}
    for drive in ("off", "on"):
        for odor in (0.0, 0.044):
            for wind in ("off", "left", "right"):
                out["yaw"][f"{drive}/{odor:g}/{wind}"] = spread([rows[s, drive, odor, wind]["yaw_deg_s"] for s in seeds])
            h = [(rows[s, drive, odor, "left"]["yaw_deg_s"] - rows[s, drive, odor, "right"]["yaw_deg_s"]) / 2 for s in seeds]
            out["H"][f"{drive}/{odor:g}"] = spread(h) | {"positive_seeds": int(sum(v > 0 for v in h)), "negative_seeds": int(sum(v < 0 for v in h)), "values": h}
            for wind in ("left", "right"):
                for g in ACTIVE[wind]:
                    d = [(rows[s, drive, odor, wind]["spikes"][g] - rows[s, drive, odor, "off"]["spikes"][g]) / JO_SIZES[g] for s in seeds]
                    out["input"][f"JO {drive}/{odor:g}/{wind}/{g}"] = spread(d)
            for wind in ("off", "left", "right"):
                out["input"][f"JO total {drive}/{odor:g}/{wind}"] = {g: spread([rows[s, drive, odor, wind]["spikes"][g] for s in seeds])["mean"] for g in JO_SIZES}
            lean_w = [(rows[s, drive, odor, "left"]["yaw_deg_s"] + rows[s, drive, odor, "right"]["yaw_deg_s"]) / 2 - rows[s, drive, odor, "off"]["yaw_deg_s"] for s in seeds]
            out.setdefault("wind_lean", {})[f"{drive}/{odor:g}"] = spread(lean_w)
            for side in ("left", "right"):
                out["input"][f"DNa02_{side}_hz {drive}/{odor:g}/off"] = spread(
                    [rows[s, drive, odor, "off"]["spikes"][f"DNa02_{side}"] / dur for s in seeds])
    jo_ok = all(v["mean"] > v["sd"] for k, v in out["input"].items() if k.startswith("JO ") and not k.startswith("JO total"))
    l, r = out["input"]["DNa02_left_hz on/0/off"], out["input"]["DNa02_right_hz on/0/off"]
    off_l, off_r = out["input"]["DNa02_left_hz off/0/off"], out["input"]["DNa02_right_hz off/0/off"]
    dn_ok = 15 <= l["mean"] <= 25 and 15 <= r["mean"] <= 25 and abs(l["mean"] - r["mean"]) < 5
    off_ok = all(out["input"][f"DNa02_{sd}_hz off/{o:g}/off"]["mean"] < 5 for sd in ("left", "right") for o in (0.0, 0.044))
    out["input_pass"] = {"jo": jo_ok, "dna02_on_in_range": dn_ok, "dna02_off_low": off_ok}
    H_on, H_off = out["H"]["on/0.044"], out["H"]["off/0.044"]
    imp = spread(np.array(H_on["values"]) - np.array(H_off["values"]))
    out["improvement_on_minus_off_0.044"] = imp
    c1 = H_on["mean"] > H_on["sd"] and H_on["positive_seeds"] >= 7 and H_on["mean"] >= 20
    c2 = imp["mean"] > imp["sd"]
    down = H_on["mean"] < -H_on["sd"] and H_on["negative_seeds"] >= 7
    out["criteria"] = {"upwind_with_walking_mode": c1, "better_than_off": c2, "downwind_beyond_sd": down}
    if not (jo_ok and dn_ok and off_ok):
        out["verdict"] = "not readable (input check failed)"
    else:
        within = abs(H_on["mean"]) <= H_on["sd"]
        out["verdict"] = ("PASS" if c1 and c2 else "FAIL: turns downwind" if down else
                          "FAIL: wind side within noise" if within else "FAIL")
    lean = spread([rows[s, "on", 0.0, "off"]["yaw_deg_s"] - rows[s, "off", 0.0, "off"]["yaw_deg_s"] for s in seeds])
    out["lean_on_minus_off_air"] = lean
    (run / "score.json").write_text(json.dumps(out, indent=1))
    print("verdict:", out["verdict"], "| input:", out["input_pass"])
    for k, v in out["H"].items():
        print(f"H {k}: {v['mean']:+.2f} (SD {v['sd']:.2f}), positive seeds {v['positive_seeds']}/8")
    print(f"improvement on-off at 0.044: {imp['mean']:+.2f} (SD {imp['sd']:.2f}); lean on-off air {lean['mean']:+.2f} (SD {lean['sd']:.2f})")


if __name__ == "__main__":
    main()
