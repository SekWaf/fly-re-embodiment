"""staged-fit-PLAN.md: calibration gate and the held-out smell + wind test. usage: h_heldout.py SEEDS   (brain files runs/brain-audit/fit5/seed{}.pt)"""
import sys, math, json
from common import *
from focus import leg_replay
from fly_reembodiment.brain.ratemodel import load_wiring
ANG = [None, 45, -45, 90, -90, 135, -135, 166, -166]; COND = [(a, s) for s in (0., .135) for a in ANG]; FILE = "runs/brain-audit/fit5/seed{}.pt"
if __name__ == "__main__":
    m, p = build(3); legs = leg_replay(p, "active-24209-left"); typ, side = p.typ, p.side; out = {}
    for d in map(int, sys.argv[1].split(",")):
        m.load_state_dict(weights(FILE, d)); net = Batch(m, p, len(COND)); net.step(np.tile(p.frame()[:, None], (1, len(COND))), 80); acc = 0
        for j in range(60):
            leg = dict(zip(p.mech_pos, legs[j + 50])); r = net.step(np.stack([p.frame((s, s), None if a is None else math.radians(a), leg_hz=leg) for a, s in COND], 1))
            if j >= 20: acc = acc + r / 40
        np.save(OUT / f"c_F{d}.npy", acc.astype(np.float32)); ix = {c: i for i, c in enumerate(COND)}
        f = lambda t, c: acc[(typ == t) & (side == "left"), ix[c]].mean() - acc[(typ == t) & (side == "right"), ix[c]].mean()
        y = lambda a, s: ((4 * f("DNa02", (a, s)) + f("DNa01", (a, s))) - (4 * f("DNa02", (-a, s)) + f("DNa01", (-a, s)))) / 2
        g = json.load(open(f"runs/brain-audit/fit5/seed{d}.json"))["fit"]; e = [abs(o["left"] - o["target"]) / o["target"] for o in g["olsen"]]; W = g["wind60 left"]; last = [x for x in json.load(open(f"runs/brain-audit/fit5/seed{d}.json"))["log"] if "lh" in x]
        last = min(last, key=lambda x: x["total"]); ray = g["ray"]["DNa02 smell left"]
        cal = dict(relay=float(np.median(e)), lh=last["lh"], mbon=last["mbon"], LAL138=W["LAL138"], PFNa=W["PFNa"], dna02=g["dna02_rest_fit_target_19"], oneside=ray["DNa02 left"])
        ok = dict(relay=cal["relay"] <= .3, lh=cal["lh"] <= .85, mbon=cal["mbon"] <= .6, LAL138=18 <= W["LAL138"]["rest"] <= 44 and W["LAL138"]["right"] >= 4 and W["LAL138"]["left"] <= -4, PFNa=8 <= W["PFNa"]["left"] <= 34, dna02=9 <= cal["dna02"] <= 29 and 9 <= cal["oneside"] <= 19)
        t = {a: dict(clean=y(a, 0.), smell=y(a, .135)) for a in (45, 90, 135, 166)}; passed = all(t[a]["smell"] >= 12 and t[a]["smell"] - t[a]["clean"] >= 8 for a in (45, 90))
        out[d] = dict(cal=cal, ok=ok, turn=t, passed=passed); print(d, "calibration", ok, cal); print("   turn toward wind deg/s", {a: {k: round(float(v), 1) for k, v in x.items()} for a, x in t.items()}, "PASS" if passed else "fail", flush=True)
    (OUT / "h_heldout.json").write_text(json.dumps(out, default=float, indent=1))
