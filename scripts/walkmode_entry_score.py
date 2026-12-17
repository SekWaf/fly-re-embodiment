"""Score docs/tracks/walkmode-entry-PLAN.md from runs/walkmode-entry/w1,w2 (or --root for a dry run). Written before scoring."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fly_reembodiment.brain import malecns

ap = argparse.ArgumentParser()
ap.add_argument("--root", default="runs/walkmode-entry")
ap.add_argument("--mirror-root", default="runs/walkmode-mirror")
ap.add_argument("--no-repro", action="store_true", help="dry run on synthetic data only")
A = ap.parse_args()
R = A.root
SETS = ("as_is", "boost_R", "cut_L")
ARMS = [f"{w}|{s}" for s in SETS for w in ("off", "E_left", "E_right")] + ["E_right_x1.4|as_is", "E_right_x2|as_is"]
PLANNED = {"as_is": {"L->PS234": 29.975, "L->PS261": 33.825, "R->PS234": 17.05, "R->PS261": 26.95},
           "boost_R": {"L->PS234": 29.975, "L->PS261": 33.825, "R->PS234": 29.975, "R->PS261": 33.825},
           "cut_L": {"L->PS234": 17.05, "L->PS261": 26.95, "R->PS234": 17.05, "R->PS261": 26.95}}
rows, counts, metas, applied = [], [], [], {}
for w in ("w1", "w2"):
    d = json.loads(Path(f"{R}/{w}/trials.json").read_text())
    assert d["replicate_identical"], w
    assert d["gain"] == 15.0 and d["drive_hz"] == 177.0 and d["odor"] == 0.044 and d["steps"] == 200, w
    metas.append((d["manifest_sha256"], d["weights_sha256"]))
    for k, vs in d["applied_totals"].items():
        applied.setdefault(k, []).extend(vs)
    rows += d["rows"]
    z = np.load(f"{R}/{w}/all_counts.npz")
    counts.append(z["counts"])
    ids = z["neuron_ids"].astype(str)
counts = np.concatenate(counts).astype(float)
assert metas[0] == metas[1]
assert sorted({r["seed"] for r in rows}) == list(range(157, 169))
assert all(sorted(r["arm"] for r in rows if r["seed"] == s) == sorted(ARMS) for s in range(157, 169))
t = malecns.annotations(Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0"))
t.index = t.index.astype(str)
ty = t["type"].fillna("").astype(str).reindex(ids).fillna("").to_numpy()
sd = pd.Series(malecns._side(t), index=t.index).reindex(ids).fillna("").to_numpy()
cell = lambda T, s: (ty == T) & (sd == s)
df = pd.DataFrame([{"seed": r["seed"], "arm": r["arm"], "yaw": r["yaw_deg_s"], "L": r["spikes"]["DNa02_left"] / 4,
                    "R": r["spikes"]["DNa02_right"] / 4, "E_left_pc": r["spikes"]["E_left"] / 157,
                    "E_right_pc": r["spikes"]["E_right"] / 157,
                    "PS196_a_L": counts[i, cell("PS196_a", "L")].sum(), "PS196_a_R": counts[i, cell("PS196_a", "R")].sum(),
                    "PS059_L": counts[i, cell("PS059", "L")].sum(), "PS059_R": counts[i, cell("PS059", "R")].sum()}
                   for i, r in enumerate(rows)])
P = lambda col: df.pivot(index="seed", columns="arm", values=col)
yaw, L, Rr = P("yaw"), P("L"), P("R")
ms = lambda x: {"mean": float(np.mean(x)), "sd": float(np.std(x, ddof=1)), "n": int(len(x)),
                "pos": int((np.asarray(x) > 0).sum()), "neg": int((np.asarray(x) < 0).sum())}
beyond = lambda x: abs(np.mean(x)) > np.std(x, ddof=1)
up = lambda x: bool(np.mean(x) > 0 and beyond(x) and (np.asarray(x) > 0).sum() >= 9)
off_of = lambda a: "off|" + a.split("|")[1]
chk = {}
for a in ARMS:
    if a.startswith("off"):
        continue
    col = "E_left_pc" if a.startswith("E_left") else "E_right_pc"
    x = P(col)[a] - P(col)[off_of(a)]
    chk[f"driven ({a})"] = bool(x.mean() > x.std(ddof=1))
chk["as_is off DNa02 >= 10 Hz"] = bool(L["off|as_is"].mean() >= 10 and Rr["off|as_is"].mean() >= 10)
chk["applied totals as planned"] = all(abs(v[k] - PLANNED[s][k]) < 1e-6 for s, vs in applied.items() for v in vs for k in v)
chk["all sets applied"] = sorted(applied) == sorted(SETS)
if not A.no_repro:
    g = []
    for w in ("w1", "w2"):
        g += json.loads(Path(f"{A.mirror_root}/{w}/trials.json").read_text())["rows"]
    gy = {(r["seed"], r["arm"]): r["yaw_deg_s"] for r in g}
    chk["reproduces walkmode-mirror"] = bool(all(yaw.loc[s, f"{w}|as_is"] == gy[(s, w)] for s in yaw.index
                                                for w in ("off", "E_left", "E_right")))
    mc, mrows = [], []
    for w in ("w1", "w2"):
        mrows += json.loads(Path(f"{A.mirror_root}/{w}/trials.json").read_text())["rows"]
        zz = np.load(f"{A.mirror_root}/{w}/all_counts.npz"); mc.append(zz["counts"])
        assert (zz["neuron_ids"].astype(str) == ids).all()
    mc = np.concatenate(mc)
    mi = {(r["seed"], r["arm"]): i for i, r in enumerate(mrows)}
    ei = {(r["seed"], r["arm"]): i for i, r in enumerate(rows)}
    chk["reproduces walkmode-mirror counts"] = bool(all(np.array_equal(counts[ei[(s, f"{w}|as_is")]], mc[mi[(s, w)]])
                                                       for s in range(157, 169) for w in ("off", "E_left", "E_right")))
out = {"input_checks": chk, "readable": all(chk.values())}
floor = {a: bool(min(L[a].mean(), Rr[a].mean()) < 5) for a in yaw.columns}
out["floor_limited"] = floor
loop_col = lambda a: "PS196_a_R" if a.startswith("E_left") else "PS196_a_L"
loop_rise = {a: (P(loop_col(a))[a] - P(loop_col(a))[off_of(a)]) for a in ARMS if not a.startswith("off")}
loop_level = {a: P(loop_col(a))[a] for a in ARMS if not a.startswith("off")}
rest_on = {a: P(loop_col(a))[off_of(a)] >= 30 for a in ARMS if not a.startswith("off")}
loop_on = {a: int(((v >= 30) & ~rest_on[a]).sum()) for a, v in loop_level.items()}   # wind-driven (review fix 1)
rest_n = {a: int(v.sum()) for a, v in rest_on.items()}
out["loop_on_at_wind_off_for_arm"] = rest_n
out["loop_on_at_wind_off"] = {s_: {"PS196_a_L": int((P("PS196_a_L")[f"off|{s_}"] >= 30).sum()),
                                   "PS196_a_R": int((P("PS196_a_R")[f"off|{s_}"] >= 30).sum())} for s_ in SETS}
shift = {a: yaw[a] - yaw[off_of(a)] for a in ARMS if not a.startswith("off")}
out["loop_on_seeds"] = loop_on
out["loop_rise"] = {a: ms(v) for a, v in loop_rise.items()}
out["shift"] = {a: ms(v) for a, v in shift.items()}
Rx2 = shift["E_left|cut_L"] - shift["E_left|as_is"]
out["R_cut_L"] = ms(Rx2)
out["DNa02_hz"] = {a: {"L": float(L[a].mean()), "R": float(Rr[a].mean())} for a in yaw.columns}
out["PS059"] = {a: {c: float(P(c)[a].mean()) for c in ("PS059_L", "PS059_R")} for a in yaw.columns}
pred = {}
fl = lambda a: floor[a] or floor[off_of(a)]
on1 = loop_on["E_right|boost_R"]
if rest_n["E_right|boost_R"] >= 4:
    pred["X1"] = "partial, not readable for loop (>= 4 seeds on at wind off)"
elif on1 <= 3:
    pred["X1"] = "counts against (loop on in <= 3/12)"
elif on1 >= 9 and not fl("E_right|boost_R") and up(shift["E_right|boost_R"]):
    pred["X1"] = "holds"
else:
    pred["X1"] = "partial" + (" (yaw floor-limited)" if fl("E_right|boost_R") else "")
on2 = loop_on["E_left|cut_L"]
if rest_n["E_left|cut_L"] >= 4:
    pred["X2"] = "partial, not readable for loop (>= 4 seeds on at wind off)"
elif on2 >= 9:
    pred["X2"] = "counts against (loop on in >= 9/12)"
elif on2 <= 3 and not (fl("E_left|cut_L") or fl("E_left|as_is")) and up(Rx2):
    pred["X2"] = "holds"
else:
    pred["X2"] = "partial" + (" (yaw floor-limited)" if fl("E_left|cut_L") or fl("E_left|as_is") else "")
pred["X3"] = {a: {"loop_on_seeds": loop_on[a], "on_at_wind_off": rest_n[a], "shift": ms(shift[a]), "floor_limited": fl(a)}
              for a in ("E_right_x1.4|as_is", "E_right_x2|as_is")}
if pred["X1"] == "holds" and pred["X2"] == "holds":
    pred["verdict"] = "consistent with the crossing link accounting for the side difference (held still, this model)"
elif pred["X1"].startswith("counts against") and pred["X2"].startswith("counts against"):
    pred["verdict"] = "counts against the crossing link"
else:
    pred["verdict"] = "partial"
if not out["readable"]:
    pred = {k: "not readable" for k in pred}
out["predictions"] = pred
Path(f"{R}/score.json").write_text(json.dumps(out, indent=1))
print(json.dumps({"readable": out["readable"], "failed": [k for k, v in chk.items() if not v], "predictions": pred}, indent=1))
print("loop on seeds:", json.dumps(loop_on))
print("shift mean sd pos neg:", json.dumps({a: [round(v["mean"], 1), round(v["sd"], 1), v["pos"], v["neg"]] for a, v in out["shift"].items()}))
