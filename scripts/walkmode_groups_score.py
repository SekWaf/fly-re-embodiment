"""Score docs/tracks/walkmode-groups-PLAN.md from runs/walkmode-groups/w1,w2. Written before scoring."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fly_reembodiment.brain import malecns

rows, counts, ids, metas = [], [], None, []
EXPECT = {"E_left": 1166.7, "E_right": 1166.7, "C_left": 233.3, "C_right": 233.3}
ARM_GROUPS = {"off": [], "E_left": ["E_left"], "E_right": ["E_right"], "C_left": ["C_left"], "C_right": ["C_right"],
              "matched_left": ["C_left", "E_right"], "matched_right": ["C_right", "E_left"], "matched_front": ["E_left", "E_right"]}
for w in ("w1", "w2"):
    d = json.loads(Path(f"runs/walkmode-groups/{w}/trials.json").read_text())
    assert d["replicate_identical"], w
    assert d["gain"] == 15.0 and d["drive_hz"] == 177.0 and d["odor"] == 0.044 and d["steps"] == 200, w
    for arm, gs in ARM_GROUPS.items():
        for g, v in d["input_hz_sum"][arm].items():
            assert (abs(v - EXPECT[g]) <= 0.01 * EXPECT[g]) if g in gs else v == 0, (w, arm, g, v)
    metas.append((d["manifest_sha256"], d["weights_sha256"]))
    rows += d["rows"]; z = np.load(f"runs/walkmode-groups/{w}/all_counts.npz")
    counts.append(z["counts"]); ids = z["neuron_ids"].astype(str)
counts = np.concatenate(counts).astype(float)
assert metas[0] == metas[1], "workers differ in manifest or weights"
assert sorted({r["seed"] for r in rows}) == list(range(145, 157)), "seeds"
assert all(sum(1 for r in rows if r["seed"] == sd_) == 8 for sd_ in range(145, 157)), "8 arms per seed"
t = malecns.annotations(Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0"))
t.index = t.index.astype(str)
ty = t["type"].fillna("").astype(str).reindex(ids).fillna("").to_numpy()
sd = pd.Series(malecns._side(t), index=t.index).reindex(ids).fillna("").to_numpy()
extra = {f"{k}_{s}": counts[:, (ty == k) & (sd == s)].sum(1) for k in ("MDN", "DNpe023") for s in ("L", "R")}
N = {"C_left": 46, "C_right": 22, "E_left": 157, "E_right": 110}
df = pd.DataFrame([{"seed": r["seed"], "arm": r["arm"], "yaw": r["yaw_deg_s"],
                    "L": r["spikes"]["DNa02_left"] / 4, "R": r["spikes"]["DNa02_right"] / 4,
                    **{f"{g}_pc": r["spikes"][g] / n for g, n in N.items()},
                    **{k: v[i] for k, v in extra.items()}} for i, r in enumerate(rows)])
P = lambda col: df.pivot(index="seed", columns="arm", values=col)
yaw, L, R = P("yaw"), P("L"), P("R")
n = len(yaw)
ms = lambda x: {"mean": float(np.mean(x)), "sd": float(np.std(x, ddof=1)), "n": int(len(x)),
                "pos": int((np.asarray(x) > 0).sum()), "neg": int((np.asarray(x) < 0).sum())}
beyond = lambda x: abs(np.mean(x)) > np.std(x, ddof=1)
up = lambda x: bool(np.mean(x) > 0 and beyond(x) and (np.asarray(x) > 0).sum() >= 9)
down = lambda x: bool(np.mean(x) < 0 and beyond(x) and (np.asarray(x) < 0).sum() >= 9)
within = lambda x: not beyond(x)
DRIVEN = {"E_left": ["E_left"], "E_right": ["E_right"], "C_left": ["C_left"], "C_right": ["C_right"],
          "matched_left": ["C_left", "E_right"], "matched_right": ["C_right", "E_left"], "matched_front": ["E_left", "E_right"]}
out = {"n_seeds": n}
chk = {}
for arm, gs in DRIVEN.items():
    for g in N:
        x = P(f"{g}_pc")[arm] - P(f"{g}_pc")["off"]
        chk[f"{arm}: {g} {'driven' if g in gs else 'undriven'}"] = bool(x.mean() > x.std(ddof=1)) if g in gs else bool(x.mean() <= x.std(ddof=1))
chk["off DNa02 15-25 Hz"] = bool(all(15 <= m <= 25 for m in (L["off"].mean(), R["off"].mean())))
chk["off DNa02 |L-R| < 5"] = bool(abs(L["off"].mean() - R["off"].mean()) < 5)
out["input_checks"] = chk; out["readable"] = all(chk.values())
floor = {arm: bool(min(L[arm].mean(), R[arm].mean()) < 5) for arm in yaw.columns}
out["floor_limited"] = floor
shift = {arm: yaw[arm] - yaw["off"] for arm in yaw.columns if arm != "off"}
out["shift"] = {a: ms(v) for a, v in shift.items()}
out["DNa02_hz"] = {a: {"L": float(L[a].mean()), "R": float(R[a].mean())} for a in yaw.columns}
out["DNa02_shift"] = {a: {"L": ms(L[a] - L["off"]), "R": ms(R[a] - R["off"])} for a in yaw.columns if a != "off"}
LR = L + R
out["brake"] = {a: ms(1 - LR[a] / LR["off"]) for a in yaw.columns if a != "off"}
out["MDN_DNpe023_spikes"] = {a: {k: float(P(k)[a].mean()) for k in extra} for a in yaw.columns}
S_E = shift["E_left"] + shift["E_right"]; S_C = shift["C_left"] + shift["C_right"]
H = (yaw["matched_left"] - yaw["matched_right"]) / 2
out["S_E"], out["S_C"], out["H"] = ms(S_E), ms(S_C), ms(H)
pred = {}
sc = lambda arms, fn: "floor-limited" if any(floor[a] for a in arms) else fn()
pred["P1"] = sc(["E_left", "matched_right"], lambda: "holds" if (down(shift["E_left"]) and abs(shift["E_left"].mean()) >= 0.5 * abs(shift["matched_right"].mean())) else "fails")
pred["P2"] = sc(["E_right"], lambda: "counts against" if up(shift["E_right"]) else ("holds" if within(shift["E_right"]) else "fails"))
pred["P3"] = sc(["C_left", "C_right"], lambda: "holds" if (within(shift["C_left"]) and within(shift["C_right"])) else "fails")
pred["P4"] = sc(["matched_front"], lambda: "holds" if down(shift["matched_front"]) else "fails")
pred["P5"] = sc(["matched_left", "matched_right"], lambda: "holds" if (up(H) and H.mean() < 20) else "fails")
eff = lambda x: beyond(x) and max((np.asarray(x) > 0).sum(), (np.asarray(x) < 0).sum()) >= 9
signs = f"E_left shift {shift['E_left'].mean():+.1f}, E_right shift {shift['E_right'].mean():+.1f}"
def mirror():
    if not (eff(shift["E_left"]) or eff(shift["E_right"])):
        return "uninformative (neither E shift beyond SD)"
    if eff(S_E):
        return f"E groups do not mirror (S_E beyond SD; {signs})"
    return f"E groups mirror at equal input ({signs})"
pred["E mirror"] = sc(["E_left", "E_right"], mirror)
pred["one-sided E path idea"] = "counts against" if (pred["P2"] == "counts against" or pred["E mirror"].startswith("E groups mirror")) else (
    "not contradicted" if pred["E mirror"].startswith("E groups do not") else "untested")
if not out["readable"]:
    pred = {k: "not readable" for k in pred}
out["predictions"] = pred
Path("runs/walkmode-groups/score.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ("readable", "predictions", "S_E", "S_C", "H")}, indent=1))
print("seeds per arm:", df.groupby("arm").seed.nunique().to_dict())
print("failed checks:", [k for k, v in chk.items() if not v])
print(json.dumps({a: round(v["mean"], 1) for a, v in out["shift"].items()}), json.dumps(out["DNa02_hz"]))
