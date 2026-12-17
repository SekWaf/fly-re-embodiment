"""Score docs/tracks/walkmode-smellgate-PLAN.md from runs/walkmode-smellgate/w1,w2 (or --root for a dry run).
Written before scoring."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fly_reembodiment.brain import malecns

ap = argparse.ArgumentParser()
ap.add_argument("--root", default="runs/walkmode-smellgate")
ap.add_argument("--groups-root", default="runs/walkmode-groups")
ap.add_argument("--no-repro", action="store_true", help="dry run on synthetic data only")
A = ap.parse_args()
R = A.root
WINDS = ("off", "E_left", "matched_left", "matched_right")
SM = ("smell", "nosmell")
ARMS = [f"{w}|{s}" for s in SM for w in WINDS]
rows, counts, metas = [], [], []
for w in ("w1", "w2"):
    d = json.loads(Path(f"{R}/{w}/trials.json").read_text())
    assert d["replicate_identical"], w
    assert d["gain"] == 15.0 and d["drive_hz"] == 177.0 and d["steps"] == 200, w
    assert d["smell"] == {"smell": 0.044, "nosmell": 0.0}, w
    metas.append((d["manifest_sha256"], d["weights_sha256"]))
    rows += d["rows"]
    z = np.load(f"{R}/{w}/all_counts.npz")
    counts.append(z["counts"])
    ids = z["neuron_ids"].astype(str)
counts = np.concatenate(counts).astype(float)
assert metas[0] == metas[1]
assert sorted({r["seed"] for r in rows}) == list(range(145, 157))
assert all(sorted(r["arm"] for r in rows if r["seed"] == s) == sorted(ARMS) for s in range(145, 157))
t = malecns.annotations(Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0"))
t.index = t.index.astype(str)
ty = t["type"].fillna("").astype(str).reindex(ids).fillna("").to_numpy()
sdx = t["side"].fillna("").astype(str).reindex(ids).fillna("").to_numpy()
orn = np.char.startswith(ty.astype(str), "ORN_") & np.isin(sdx, ["left", "right"])  # review fix 3: only driven sides
assert orn.sum() > 100
JO = {"E_left": 157, "E_right": 110, "C_left": 46, "C_right": 22}
GROUPS = {"E_left": ("E_left",), "matched_left": ("C_left", "E_right"), "matched_right": ("C_right", "E_left")}
df = pd.DataFrame([{"seed": r["seed"], "arm": r["arm"], "yaw": r["yaw_deg_s"], "L": r["spikes"]["DNa02_left"] / 4,
                    "R": r["spikes"]["DNa02_right"] / 4, "orn": counts[i, orn].sum(),
                    **{f"{g}_pc": r["spikes"][g] / n for g, n in JO.items()}} for i, r in enumerate(rows)])
P = lambda col: df.pivot(index="seed", columns="arm", values=col)
yaw, L, Rr = P("yaw"), P("L"), P("R")
ms = lambda x: {"mean": float(np.mean(x)), "sd": float(np.std(x, ddof=1)), "se": float(np.std(x, ddof=1) / np.sqrt(len(x))), "n": int(len(x)),
                "pos": int((np.asarray(x) > 0).sum()), "neg": int((np.asarray(x) < 0).sum())}
beyond = lambda x: abs(np.mean(x)) > np.std(x, ddof=1)
chk = {}
for w in WINDS:
    x = P("orn")[f"{w}|smell"] - P("orn")[f"{w}|nosmell"]
    chk[f"smell cells driven ({w})"] = bool(x.mean() > x.std(ddof=1))
for s in SM:
    for w, gs in GROUPS.items():
        for g in gs:
            x = P(f"{g}_pc")[f"{w}|{s}"] - P(f"{g}_pc")[f"off|{s}"]
            chk[f"{g} driven ({w}|{s})"] = bool(x.mean() > x.std(ddof=1))
    chk[f"off|{s} DNa02 >= 10 Hz"] = bool(L[f"off|{s}"].mean() >= 10 and Rr[f"off|{s}"].mean() >= 10)
if not A.no_repro:
    g = []
    for w in ("w1", "w2"):
        g += json.loads(Path(f"{A.groups_root}/{w}/trials.json").read_text())["rows"]
    gy = {(r["seed"], r["arm"]): r["yaw_deg_s"] for r in g}
    chk["reproduces walkmode-groups"] = bool(all(yaw.loc[s, f"{w}|smell"] == gy[(s, w)] for s in yaw.index for w in WINDS))
out = {"input_checks": chk, "readable": all(chk.values())}
floor = {a: bool(min(L[a].mean(), Rr[a].mean()) < 5) for a in yaw.columns}
out["floor_limited"] = floor
shift = {f"{w}|{s}": yaw[f"{w}|{s}"] - yaw[f"off|{s}"] for s in SM for w in WINDS if w != "off"}
G = {w: shift[f"{w}|smell"] - shift[f"{w}|nosmell"] for w in WINDS if w != "off"}
out["shift"] = {k: ms(v) for k, v in shift.items()}
out["G"] = {k: ms(v) for k, v in G.items()}
out["DNa02_hz"] = {a: {"L": float(L[a].mean()), "R": float(Rr[a].mean())} for a in yaw.columns}
out["orn_spikes"] = {a: float(P("orn")[a].mean()) for a in yaw.columns}


def gate(w):
    if any(floor[f"{x}|{s}"] for x in (w, "off") for s in SM):
        return "floor-limited"
    x = G[w]
    n_neg, n_pos = int((x < 0).sum()), int((x > 0).sum())
    if x.mean() < 0 and beyond(x) and n_neg >= 9:
        return "holds (left-antenna E path only; mirror not testable): smell makes the rightward wind turn larger"
    if not beyond(x):
        return "counts against: no detectable smell gating"
    if x.mean() > 0 and n_pos >= 9:
        return "counts against: smell reduces the wind turn"
    return "unclear (beyond SD, under 9/12 seeds)"


pred = {"P1 E_left": gate("E_left"), "P2 wind from the right": gate("matched_right")}
# review fix 2: specificity - a same-sign smell effect beyond SD on the non-steering wind arm means a general smell
# effect on yaw, not gating of the wind turn
gl, ge = G["matched_left"], G["E_left"]
spec = bool(beyond(gl) and np.sign(gl.mean()) == np.sign(ge.mean()))
out["specificity_general_smell_effect"] = spec
if spec:
    for k in pred:
        if pred[k].startswith("holds"):
            pred[k] = "general smell effect on yaw, not wind gating (G on wind from the left is beyond SD, same sign)"
if not out["readable"]:
    pred = {k: "not readable" for k in pred}
out["predictions"] = pred
Path(f"{R}/score.json").write_text(json.dumps(out, indent=1))
print(json.dumps({"readable": out["readable"], "failed": [k for k, v in chk.items() if not v], "predictions": pred}, indent=1))
print("shift mean sd pos neg:", json.dumps({k: [round(v["mean"], 1), round(v["sd"], 1), v["pos"], v["neg"]] for k, v in out["shift"].items()}))
print("G mean sd pos neg:", json.dumps({k: [round(v["mean"], 1), round(v["sd"], 1), v["pos"], v["neg"]] for k, v in out["G"].items()}))
