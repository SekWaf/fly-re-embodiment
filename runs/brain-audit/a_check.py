"""Plan part A: recompute every sensory input of the walking trials from positions, with formulas written out here (not imported from the loop's port code).
Antenna positions were not saved per window, so they are rebuilt from body position + heading + the starting offset (approximate; reported apart)."""
import glob, json, math, re, sys
import numpy as np, pandas as pd
from common import *
from fly_reembodiment.plume import PuffPlume      # random puff draws only
from fly_reembodiment.brain.ratemodel import load_wiring
from fly_reembodiment.orn import type_responses
from fly_reembodiment.rate_loop import SPONT
w = load_wiring("left_orns+even"); typ = w.table.type.fillna("").to_numpy(str); side = w.side; DT = .02
acv = type_responses(json.load(open("configs/circuits/orn_responses_acv_v783.json")))
orn = {s: typ[np.char.startswith(typ, "ORN_") & (side == s)] for s in ("left", "right")}
REST = {s: np.array([SPONT.get(t[4:], 8.) for t in orn[s]]) for s in orn}; PAT = {s: np.array([acv.get(t[4:], 0.) for t in orn[s]]) for s in orn}
nJO = None
def smell_counts(c, s):   # low-pass .1 s, divisive adaptation .5 s (ka .03), saturation k .1, slow subtraction 3 s x .4, floor at 0
    x = a = 0.; sub = np.zeros(len(PAT[s])); out = []
    for v in c:
        x += (1 - math.exp(-DT / .1)) * (v - x); a += (1 - math.exp(-DT / .5)) * (x - a); y = x / (1 + a / .03); r = PAT[s] * y / (y + .1)
        sub += (1 - math.exp(-DT / 3)) * (r - sub); out.append(np.maximum(REST[s] + r - .4 * sub, 0).sum() * DT)
    return np.array(out)
def rot(a): return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
rows = []
for f in sorted(glob.glob("runs/brain-audit/out/walk/T*-600.json")):
    d, h, deg, arm, k = re.match(r".*T(\d+)-(\w+)-(-?\d+)-(\w+)-p(\d)-600", f).groups()
    if arm not in ("smell", "nosmell", "nowind"): continue
    t = json.load(open(f)); R = t["rows"]; i0 = t["initial"]; deg = int(deg)
    xy = np.array([i0["position_mm"][:2]] + [r["xy"] for r in R])[:-1]; yaw = np.array([i0["yaw_rad"]] + [r["yaw"] for r in R])[:-1]   # pose when the window was sensed
    M = rot(math.radians(abs(deg) - 90)); M = np.diag([1, -1]) @ M if deg < 0 else M; M = rot(i0["yaw_rad"]) @ M; o = np.array(i0["position_mm"][:2])
    food = o + M @ [0, 10.]; off = {s: rot(-i0["yaw_rad"]) @ (np.array(i0[f"antenna_{s}_mm"][:2]) - o) for s in ("left", "right")}
    P = PuffPlume((0., 10.), -math.pi / 2, seed=t["seed"] * 100, wind_mm_s=150.); P.warm_up(1.5, DT); B = []; C = {"left": [], "right": []}
    for j in range(len(R)):
        P.step(DT); v = M @ -(P.wind_mm_s * P.down + P.meander * P.cross); B.append((math.atan2(v[1], v[0]) - yaw[j] + math.pi) % (2 * math.pi) - math.pi)
        for s in C: C[s].append(P.concentration(M.T @ (xy[j] + rot(yaw[j]) @ off[s] - o)))
    B = np.array(B); rec = np.array([(r["bearing"] + math.pi) % (2 * math.pi) - math.pi for r in R]); amb = np.array([r["ambient"] for r in R]); row = dict(donor=d, head=h, deg=deg, arm=arm, food_err=np.abs(food - t["target"]).max(), bearing_err=np.degrees(np.abs((B - rec + np.pi) % (2 * np.pi) - np.pi)).max())
    for j, (s, ax) in enumerate((("left", -45), ("right", 45))):
        got = np.array([r["input"]["orn_" + s] for r in R]); want = smell_counts(amb[:, j] if arm != "nosmell" else np.zeros(len(R)), s); row["smell_err_" + s] = np.abs(got / want - 1).max()
        cos = np.cos(B - math.radians(ax)) * (arm != "nowind")
        for z, g in (("E", 1), ("C", -1)):
            n = ((np.char.startswith(typ, "JO-" + z)) & (side == s)).sum(); got = np.array([r["input"][f"{z}_{s}"] for r in R]); row[f"wind_err_{z}_{s}"] = np.abs(got - n * 15 * np.maximum(0, g * cos) * DT).max() / (n * 15 * DT)
        c = np.array(C[s]); row["odor_r_" + s] = np.corrcoef(c, amb[:, j])[0, 1] if c.std() else np.nan
    row["odor_mean"] = amb.mean(); row["odor_first2s"] = amb[:100].mean(); row["smell_LR_2s"] = np.mean([r["input"]["orn_left"] - r["input"]["orn_right"] for r in R[:100]])
    row["windC_LR_2s"] = np.mean([r["input"]["C_left"] - r["input"]["C_right"] for r in R[:100]]); row["windE_LR_2s"] = np.mean([r["input"]["E_left"] - r["input"]["E_right"] for r in R[:100]]); rows.append(row)
d = pd.DataFrame(rows); d.to_csv(OUT / "a_rows.csv", index=False); e = [c for c in d if "err" in c]
print("trials", len(d), "worst errors"); print(d[e].max().round(6).to_string()); print("odor at antenna rebuilt vs delivered, correlation: min", round(d[["odor_r_left", "odor_r_right"]].min().min(), 4), "median", round(d[["odor_r_left", "odor_r_right"]].median().median(), 4))
d["side"] = np.sign(d.deg); print(d.groupby(["arm", "head", "side"])[["odor_first2s", "odor_mean", "smell_LR_2s", "windC_LR_2s", "windE_LR_2s"]].mean().round(4).to_string())
