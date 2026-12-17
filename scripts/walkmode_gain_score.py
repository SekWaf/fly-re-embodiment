"""Score docs/tracks/walkmode-gain-PLAN.md from runs/walkmode-gain/w1,w2. Written before scoring."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fly_reembodiment.brain import malecns

rows, counts, ids = [], [], None
for w in ("w1", "w2"):
    d = json.loads(Path(f"runs/walkmode-gain/{w}/trials.json").read_text())
    assert d["replicate_identical"], w
    rows += d["rows"]; z = np.load(f"runs/walkmode-gain/{w}/all_counts.npz")
    counts.append(z["counts"]); ids = z["neuron_ids"].astype(str)
counts = np.concatenate(counts).astype(float)
t = malecns.annotations(Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0"))
ty = t["type"].fillna("").astype(str).reindex(ids).fillna("").to_numpy()
extra = {k: counts[:, ty == k].sum(1) for k in ("MDN", "DNpe023", "GNG316")}
df = pd.DataFrame([{"seed": r["seed"], "arm": f"{r['wind']}/{r['gain']:g}{'/m' if r['matched'] else ''}",
                    "yaw": r["yaw_deg_s"], "L": r["spikes"]["DNa02_left"], "R": r["spikes"]["DNa02_right"],
                    **{f"{k}_pc": r["spikes"][k] / n for k, n in (("C_left", 46), ("C_right", 22), ("E_left", 157), ("E_right", 110))},
                    **{k: v[i] for k, v in extra.items()}} for i, r in enumerate(rows)])
P = lambda col: df.pivot(index="seed", columns="arm", values=col)
yaw, LR = P("yaw"), P("L") + P("R")
B = 1 - LR.div(LR["off/0"], axis=0)
ms = lambda x: {"mean": float(np.mean(x)), "sd": float(np.std(x, ddof=1)), "n": int(len(x)), "pos": int((np.asarray(x) > 0).sum())}
beyond = lambda x: abs(np.mean(x)) > np.std(x, ddof=1)
up = lambda x: bool(np.mean(x) > 0 and beyond(x) and (np.asarray(x) > 0).sum() >= 6)
down = lambda x: bool(np.mean(x) < 0 and beyond(x) and (np.asarray(x) < 0).sum() >= 6)
out = {"n_seeds": int(len(yaw))}
# input checks
chk = {}
active = {"left": ("C_left", "E_right"), "right": ("C_right", "E_left"), "front": ("E_left", "E_right")}
for arm in yaw.columns:
    if arm == "off/0": continue
    d = arm.split("/")[0]
    for g in active[d]:
        x = P(f"{g}_pc")[arm] - P(f"{g}_pc")["off/0"]
        chk[f"JO {g} {arm}"] = bool(x.mean() > x.std(ddof=1))
for d in ("left", "right"):
    x = P("C_left_pc")[f"{d}/15/m"] - P("C_left_pc")[f"{d}/15"] if d == "left" else P("E_left_pc")[f"{d}/15/m"] - P("E_left_pc")[f"{d}/15"]
    chk[f"matched lowers left-antenna JO {d}"] = bool(x.mean() < 0 and abs(x.mean()) > x.std(ddof=1))
offhz = {s: P(s)["off/0"] / 4 for s in ("L", "R")}
chk["wind-off DNa02 15-25 Hz"] = bool(all(15 <= offhz[s].mean() <= 25 for s in "LR"))
chk["wind-off DNa02 |L-R| < 5 Hz"] = bool(abs(offhz["L"].mean() - offhz["R"].mean()) < 5)
out["input_checks"] = chk; out["readable"] = all(chk.values())
out["DNa02_hz"] = {arm: {"L": float(P("L")[arm].mean() / 4), "R": float(P("R")[arm].mean() / 4)} for arm in yaw.columns}
out["brake"] = {arm: ms(B[arm]) for arm in yaw.columns if arm != "off/0"}
out["front_descriptive_only"] = True
out["shift_from_off"] = {arm: ms(yaw[arm] - yaw["off/0"]) for arm in yaw.columns if arm != "off/0"}
out["yaw"] = {arm: ms(yaw[arm]) for arm in yaw.columns}
out["MDN_hz_per_cell"] = {arm: float(P("MDN")[arm].mean() / 4 / 4) for arm in yaw.columns}  # 4 MDN cells, 4 s
for k in ("DNpe023", "GNG316"):
    out[f"{k}_spikes"] = {arm: float(P(k)[arm].mean()) for arm in yaw.columns}
H = {g: (yaw[f"left/{g}"] - yaw[f"right/{g}"]) / 2 for g in ("5", "15", "40", "15/m")}
out["H"] = {g: ms(h) for g, h in H.items()}
# Q1
steps = {}
grows, against_a = True, False
for d in ("left", "right"):
    for lo, hi in (("5", "15"), ("15", "40")):
        x = B[f"{d}/{hi}"] - B[f"{d}/{lo}"]; steps[f"brake {d} {hi}-{lo}"] = ms(x)
        grows &= up(x); against_a |= down(x)
h = H["40"] - H["15"]; steps["H40-H15"] = ms(h)
floor = bool(B["right/40"].mean() >= 0.95)
out["Q1_steps"], out["Q1_floor_limited"] = steps, floor
if against_a or (not floor and up(h)):
    out["Q1"] = "counts against"
elif floor:
    out["Q1"] = "floor-limited" + (" (brake grows)" if grows else "")
elif grows and down(h):
    out["Q1"] = "prediction holds"
else:
    out["Q1"] = "mixed"
# Q2
A_std = B["right/15"] - B["left/15"]; A_m = B["right/15/m"] - B["left/15/m"]; dA = A_std - A_m
out["A_std"], out["A_match"], out["A_std_minus_match"] = ms(A_std), ms(A_m), ms(dA)
if not up(A_std):
    out["Q2"] = "no asymmetry to explain"
elif up(dA) and not beyond(A_m):
    out["Q2"] = "cell count explains the asymmetry"
elif up(A_m) and not beyond(dA):
    out["Q2"] = "wiring"
else:
    out["Q2"] = "partial"
Path("runs/walkmode-gain/score.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ("readable", "input_checks", "Q1", "Q2", "H", "A_std", "A_match", "A_std_minus_match")}, indent=1))
print(json.dumps({"brake": {k: round(v["mean"], 2) for k, v in out["brake"].items()}, "MDN": {k: round(v, 1) for k, v in out["MDN_hz_per_cell"].items()},
                  "DNa02": out["DNa02_hz"]}, indent=0))
