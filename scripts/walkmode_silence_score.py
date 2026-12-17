"""Score docs/tracks/walkmode-silence-PLAN.md from runs/walkmode-silence/w1,w2. Written before scoring."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fly_reembodiment.brain import malecns

R = "runs/walkmode-silence"
SETS = ["none", "AMMC003_521009", "DNb06_L", "DNp21_L", "DNg29_L", "PS059_L", "MDN_DNpe023"]
rows, counts, metas, sil = [], [], [], None
for w in ("w1", "w2"):
    d = json.loads(Path(f"{R}/{w}/trials.json").read_text())
    assert d["replicate_identical"], w
    assert d["gain"] == 15.0 and d["drive_hz"] == 177.0 and d["odor"] == 0.044 and d["steps"] == 200, w
    metas.append((d["manifest_sha256"], d["weights_sha256"])); sil = d["silence"]
    rows += d["rows"]; z = np.load(f"{R}/{w}/all_counts.npz"); counts.append(z["counts"]); ids = z["neuron_ids"].astype(str)
counts = np.concatenate(counts).astype(float)
assert metas[0] == metas[1]
assert sorted({r["seed"] for r in rows}) == list(range(145, 157))
assert all(sum(1 for r in rows if r["seed"] == s) == 14 for s in range(145, 157))
pos = {k: i for i, k in enumerate(ids)}
t = malecns.annotations(Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0")); t.index = t.index.astype(str)
ty = t["type"].fillna("").astype(str).reindex(ids).fillna("").to_numpy()
sd = pd.Series(malecns._side(t), index=t.index).reindex(ids).fillna("").to_numpy()
df = pd.DataFrame([{"seed": r["seed"], "arm": r["arm"], "yaw": r["yaw_deg_s"], "L": r["spikes"]["DNa02_left"] / 4,
                    "R": r["spikes"]["DNa02_right"] / 4, "E_left_pc": r["spikes"]["E_left"] / 157,
                    "PS059_L": counts[i, (ty == "PS059") & (sd == "L")].sum(), "PS059_R": counts[i, (ty == "PS059") & (sd == "R")].sum(),
                    "MDN": counts[i, ty == "MDN"].sum(),
                    "silenced_spikes": counts[i, [pos[c] for c in sil[r["arm"].split("|")[1]]]].sum() if sil[r["arm"].split("|")[1]] else 0.0}
                   for i, r in enumerate(rows)])
P = lambda col: df.pivot(index="seed", columns="arm", values=col)
yaw, L, Rr = P("yaw"), P("L"), P("R")
ms = lambda x: {"mean": float(np.mean(x)), "sd": float(np.std(x, ddof=1)), "n": int(len(x)),
                "pos": int((np.asarray(x) > 0).sum()), "neg": int((np.asarray(x) < 0).sum())}
beyond = lambda x: abs(np.mean(x)) > np.std(x, ddof=1)
up = lambda x: bool(np.mean(x) > 0 and beyond(x) and (np.asarray(x) > 0).sum() >= 9)
down = lambda x: bool(np.mean(x) < 0 and beyond(x) and (np.asarray(x) < 0).sum() >= 9)
out, chk = {}, {}
for k in SETS:
    x = P("E_left_pc")[f"E_left|{k}"] - P("E_left_pc")[f"off|{k}"]
    chk[f"E_left driven ({k})"] = bool(x.mean() > x.std(ddof=1))
    if k != "none":
        chk[f"silenced silent ({k})"] = bool(df[df.arm.str.endswith("|" + k)].silenced_spikes.sum() == 0)
chk["off|none DNa02 >= 10 Hz"] = bool(L["off|none"].mean() >= 10 and Rr["off|none"].mean() >= 10)
g = []
for w in ("w1", "w2"):
    g += json.loads(Path(f"runs/walkmode-groups/{w}/trials.json").read_text())["rows"]
gy = {(r["seed"], r["arm"]): r["yaw_deg_s"] for r in g}
chk["reproduces walkmode-groups"] = bool(all(yaw.loc[s, "off|none"] == gy[(s, "off")] and yaw.loc[s, "E_left|none"] == gy[(s, "E_left")]
                                             for s in yaw.index))
out["input_checks"] = chk; out["readable"] = all(chk.values())
floor = {a: bool(min(L[a].mean(), Rr[a].mean()) < 5) for a in yaw.columns}
out["floor_limited"] = floor
T = {k: yaw[f"E_left|{k}"] - yaw[f"off|{k}"] for k in SETS}
Rk = {k: T[k] - T["none"] for k in SETS if k != "none"}
out["T"] = {k: ms(v) for k, v in T.items()}; out["R"] = {k: ms(v) for k, v in Rk.items()}
out["DNa02_hz"] = {a: {"L": float(L[a].mean()), "R": float(Rr[a].mean())} for a in yaw.columns}
out["PS059_MDN"] = {a: {c: float(P(c)[a].mean()) for c in ("PS059_L", "PS059_R", "MDN")} for a in yaw.columns}
pred = {}
fl = lambda k: floor[f"E_left|{k}"] or floor[f"off|{k}"]
def label(k):
    if fl(k): return "floor-limited"
    if up(Rk[k]): return "removes the turn" if not beyond(T[k]) else "needed (partly)"
    if down(Rk[k]): return "turn grows"
    return "no clear effect"
for k in Rk:
    pred[k] = label(k)
pred["S1 PS059_L reduces turn"] = "floor-limited" if fl("PS059_L") else ("holds" if up(Rk["PS059_L"]) else "counts against (R not > 0 beyond SD with >= 9/12)")
def s2():
    x = Rk["AMMC003_521009"]
    if fl("AMMC003_521009"): return "floor-limited"
    if up(x): return "counts against"
    if not beyond(x): return "holds (no detectable effect)"
    if down(x): return "turn grows (not a reduction)"
    return "unclear (beyond SD, under 9/12 seeds)"
pred["S2 AMMC003_521009 not needed"] = s2()
# review fix: a silenced set whose cells never fire in E_left|none cannot show anything
none_rows = [i for i, r in enumerate(rows) if r["arm"] == "E_left|none"]
out["silenced_spikes_in_E_left_none"] = {k: float(counts[np.ix_(none_rows, [pos[c] for c in sil[k]])].sum()) for k in SETS if k != "none"}
for k, v in out["silenced_spikes_in_E_left_none"].items():
    if v == 0:
        pred[k] = "silenced cells inactive anyway, not informative"
        if k == "AMMC003_521009": pred["S2 AMMC003_521009 not needed"] = "not informative (cell inactive)"
        if k == "PS059_L": pred["S1 PS059_L reduces turn"] = "not informative (cells inactive)"
if not out["readable"]:
    pred = {k: "not readable" for k in pred}
out["predictions"] = pred
Path(f"{R}/score.json").write_text(json.dumps(out, indent=1))
print(json.dumps({"readable": out["readable"], "failed": [k for k, v in chk.items() if not v], "predictions": pred}, indent=1))
print(json.dumps({k: [round(v["mean"], 1), round(v["sd"], 1), v["pos"], v["neg"]] for k, v in out["T"].items()}), "T mean sd pos neg")
print(json.dumps({k: [round(v["mean"], 1), round(v["sd"], 1), v["pos"], v["neg"]] for k, v in out["R"].items()}), "R")
