"""Score docs/tracks/walkmode-mirror-PLAN.md from runs/walkmode-mirror/w1,w2. Written before scoring
(adapted from walkmode_groups_score.py)."""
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
    d = json.loads(Path(f"runs/walkmode-mirror/{w}/trials.json").read_text())
    assert d["replicate_identical"], w
    assert d["mirror_antenna_wind"]["copies"] == 203, w
    assert d["gain"] == 15.0 and d["drive_hz"] == 177.0 and d["odor"] == 0.044 and d["steps"] == 200, w
    for arm, gs in ARM_GROUPS.items():
        for g, v in d["input_hz_sum"][arm].items():
            assert (abs(v - EXPECT[g]) <= 0.01 * EXPECT[g]) if g in gs else v == 0, (w, arm, g, v)
    metas.append((d["manifest_sha256"], d["weights_sha256"]))
    rows += d["rows"]; z = np.load(f"runs/walkmode-mirror/{w}/all_counts.npz")
    counts.append(z["counts"]); ids = z["neuron_ids"].astype(str)
counts = np.concatenate(counts).astype(float)
assert metas[0] == metas[1], "workers differ in manifest or weights"
assert sorted({r["seed"] for r in rows}) == list(range(157, 169)), "seeds"
assert all(sum(1 for r in rows if r["seed"] == sd_) == 8 for sd_ in range(157, 169)), "8 arms per seed"
t = malecns.annotations(Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0"))
t.index = t.index.astype(str)
ty = t["type"].fillna("").astype(str).reindex(ids).fillna("").to_numpy()
sd = pd.Series(malecns._side(t), index=t.index).reindex(ids).fillna("").to_numpy()
extra = {f"{k}_{s}": counts[:, (ty == k) & (sd == s)].sum(1) for k in ("MDN", "DNpe023") for s in ("L", "R")}
N = {"C_left": 46, "C_right": 46, "E_left": 157, "E_right": 157}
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
eff_dir = lambda x, sign: (up(x) if sign > 0 else down(x))
pred["M1 right E steers left"] = sc(["E_right"], lambda: "holds" if up(shift["E_right"]) else (
    "counts against" if down(shift["E_right"]) else "fails (within noise)"))
pred["M1 left E steers right"] = sc(["E_left"], lambda: "holds" if down(shift["E_left"]) else "fails")
pred["M2 E mirror"] = sc(["E_left", "E_right"], lambda: (
    "uninformative (neither E shift beyond SD)" if not (beyond(shift["E_left"]) or beyond(shift["E_right"]))
    else ("mirror (S_E within SD)" if not beyond(S_E) else f"no mirror (S_E {S_E.mean():+.1f} beyond SD)")))
pred["M3 left wind turns left"] = sc(["matched_left"], lambda: "holds" if up(shift["matched_left"]) else "fails")
pred["M3 right wind turns right"] = sc(["matched_right"], lambda: "holds" if down(shift["matched_right"]) else "fails")
pred["M4 H"] = sc(["matched_left", "matched_right"], lambda: ("H > 0 beyond SD" if up(H) else "H not beyond SD") + (
    f"; mean {H.mean():.1f} {'>=' if H.mean() >= 20 else '<'} 20 bar (descriptive)"))
both = pred["M1 right E steers left"] == "holds" and pred["M1 left E steers right"] == "holds" and pred["M2 E mirror"].startswith("mirror")
against = pred["M1 right E steers left"] in ("counts against", "fails (within noise)")
pred["verdict"] = ("mirroring restores two-sided steering (held still)" if both and pred["M3 left wind turns left"] == "holds"
                   and pred["M3 right wind turns right"] == "holds" else
                   "counts against: mirrored right antenna does not steer" if against else "partial")
if not out["readable"]:
    pred = {k: "not readable" for k in pred}
out["predictions"] = pred
Path("runs/walkmode-mirror/score.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ("readable", "predictions", "S_E", "S_C", "H")}, indent=1))
print("seeds per arm:", df.groupby("arm").seed.nunique().to_dict())
print("failed checks:", [k for k, v in chk.items() if not v])
print(json.dumps({a: round(v["mean"], 1) for a, v in out["shift"].items()}), json.dumps(out["DNa02_hz"]))
