"""confirm-cause-PLAN.md step 3: in the ORIGINAL brains, change only the firing of the corrected cells; no setting of any cell changes. Fly held still, walking legs replayed.
Conditions: 8 headings x wind 45, -45, 90, -90 x clean / vinegar 0.135. Firing forced = per cell, mean over the source brains in the same condition (their heading peak in the compass cells is part of it).
Arms: nothing; heading peak only; a relay; b recorded wind cells; c navigation centre; d all; d own (each brain's own firing); d mirrored wind; d shuffled among the same cells (within a, b, c).
usage: s3_swap.py SOURCES HOSTS OUT   e.g. N31 R31,R32,R33,R34,R35,R36,R37,R38 s3"""
import sys; SRC, HOST, NAME = sys.argv[1].split(","), sys.argv[2].split(","), sys.argv[3]; sys.argv = sys.argv[:1]
import json, math, time
from common import *
from h_compass import ph, epg, ty, w
from focus import leg_replay
FILES = {"Q": "runs/brain-audit/out/Q{}.pt", "U": "runs/brain-audit/out/U{}.pt", "S": "runs/brain-audit/out/S{}.pt", "R": "runs/rate-fit/results_v4/seed{}.pt", "F": "runs/brain-audit/fit5/seed{}.pt", "N": "runs/brain-audit/out/N{}.pt"}
kl = w.table["class"].fillna("").to_numpy(str); sd = w.side; H = [2 * np.pi * k / 8 for k in range(8)]; ANG = (45, -45, 90, -90); FULL = [(h, a, s) for h in H for s in (0., .135) for a in ANG]
of = lambda t: (ty == t) | np.char.startswith(ty, t + "_")
A = np.flatnonzero(kl == "ALPN"); C = np.flatnonzero(kl == "CX"); B = np.setdiff1d(np.flatnonzero(of("LAL138") | of("PFNa") | of("ER1") | of("ER3a")), []); ALL = np.unique(np.r_[A, B, C])
m, p = build(4); legs = leg_replay(p, "active-24209-left"); inp = np.zeros(len(ty), bool); inp[p.inputs] = True; A, B, C, ALL = [x[~inp[x]] for x in (A, B, C, ALL)]
bump = np.stack([50 * np.maximum(0, np.cos(ph - h)) for h, a, s in FULL], 1); frames = [np.stack([p.frame((s, s), math.radians(a), leg_hz=dict(zip(p.mech_pos, legs[j + 50]))) for h, a, s in FULL], 1) for j in range(60)]
load = lambda lab: m.load_state_dict(torch.load(FILES[lab[0]].format(lab[1:]), map_location="cpu", weights_only=True))
def run(hold):
    net = Batch(m, p, len(FULL), hold); net.step(np.tile(p.frame()[:, None], (1, len(FULL))), 80); acc = 0
    for j in range(60):
        r = net.step(frames[j]); acc = acc + r / 40 if j >= 20 else acc
    return acc
def turns(R):
    f = lambda t: R[(ty == t) & (sd == "left")].mean(0) - R[(ty == t) & (sd == "right")].mean(0)
    y = (4 * f("DNa02") + f("DNa01")).reshape(8, 2, 4).mean(0)   # + = left; rows clean, smell; columns 45 -45 90 -90
    t = lambda s: float(((y[s, 0] - y[s, 1]) / 2 + (y[s, 2] - y[s, 3]) / 2) / 2); sides = [float((y[1, i] - y[0, i]) * (1 if i % 2 == 0 else -1)) for i in range(4)]
    return dict(clean=t(0), smell=t(1), smell_caused=t(1) - t(0), by_wind_correct_way=sides, dna02=float(R[ty == "DNa02"].mean()))
G = 0
for s in SRC: load(s); G = G + run((epg, bump)) / len(SRC)
g = np.random.default_rng(0); perm = np.arange(len(ty)); rest_ = np.setdiff1d(B, C)
for q in (A, rest_, C): perm[q] = g.permutation(q)
mir = np.array([FULL.index((h, -a, s)) for h, a, s in FULL]); out = {"source " + "+".join(SRC): turns(G)}; print("source", turns(G), "cells", len(A), len(B), len(C), flush=True)
for lab in HOST:
    load(lab); t0 = time.time(); own = run(None); res = {"nothing": turns(own)}
    for k, hold in {"heading peak": (epg, bump), "a relay": (A, G[A]), "b wind cells": (B, G[B]), "c navigation": (C, G[C]), "d all": (ALL, G[ALL]), "d own": (ALL, own[ALL]), "d mirrored": (ALL, G[ALL][:, mir]), "d shuffled": (ALL, G[perm[ALL]])}.items(): res[k] = turns(run(hold))
    out[lab] = res; print(lab, {k: (round(v["clean"], 1), round(v["smell"], 1)) for k, v in res.items()}, round(time.time() - t0), "s", flush=True); (OUT / f"{NAME}.json").write_text(json.dumps(out, indent=1))
