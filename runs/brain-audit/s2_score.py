"""confirm-cause-PLAN.md step 2: our cells against every published number collected for the route. Table fixed before the first run.
Range = recorded mean +- 2 SD; where only read off a figure, a factor of 2; brightness recordings give a direction only. Values: last 0.2 s of 1 s, held still.
usage: s2_score.py R31 R32 ... F31 ... N31 ...   Never-fitted rows are the honest ones."""
import sys; ARGS = sys.argv[1:]; sys.argv = sys.argv[:1]
import json, math
from common import *
from h_compass import ph, epg, ty, w, glom as EG
FILES = {'Z': 'runs/brain-audit/out/v6/{}.pt', 'p': 'runs/brain-audit/out/v6/p{}.pt', 'a': 'runs/brain-audit/out/v6/a{}.pt', 'X': 'runs/brain-audit/out/QV{}.pt', "R": "runs/rate-fit/results_v4/seed{}.pt", "F": "runs/brain-audit/fit5/seed{}.pt", "N": "runs/brain-audit/out/N{}.pt", "W": "runs/brain-audit/out/W{}.pt", "M": "runs/brain-audit/out/M{}.pt", "V": "runs/brain-audit/out/V{}.pt", "P": "runs/brain-audit/out/P{}.pt", "Q": "runs/brain-audit/out/Q{}.pt"}
sd = w.side; kl = w.table["class"].fillna("").to_numpy(str); ODOR = json.load(open("runs/rate-fit/odor_glom_hz.json")); VRO = ["4-methylcyclohexanol", "3-octanol", "isopentyl acetate", "ethyl acetate"]
OLS = {"DM1": (144, 44.8), "DM4": (170, 16.3), "DL5": (167, 11.8), "VM7d": (163, 12.4)}
FRE = {"AD1a4": (0.77, 0.19, 1.50, 1.58, 30.50, 10.17), "AD1b1": (0.50, 0.63, 16.30, 13.60, 12.09, 10.42), "AD1b2": (1.22, 2.36, 18.65, 13.10, 5.20, 2.80), "AV4a1": (0.20, 0.19, 4.25, 8.17, 13.75, 11.44),
       "AV6a1": (0.03, 0.05, 8.12, 9.58, 7.73, 7.42), "PD2a2": (1.01, 0.75, 12.06, 6.39, 5.00, 2.24), "PD2b1": (0.26, 0.16, 23.40, 21.83, 18.10, 8.95), "PV4a7": (4.27, 2.02, 14.60, 11.08, 1.70, 2.59),
       "PV4b2": (0.51, 0.32, 19.38, 20.59, 3.19, 3.88), "PV5a1": (1.21, 1.47, 10.17, 9.83, 22.00, 10.12), "PV5b1": (0.42, 0.40, 17.50, 5.15, 14.75, 4.57), "PV5b2": (0.08, 0.08, 0.00, 0.00, 0.19, 0.55),
       "PV5c1": (0.19, 0.24, 3.31, 5.31, 1.86, 1.76), "PV5c2": (0.14, 0.22, 3.28, 3.77, 5.12, 4.45), "PV5c3": (0.13, 0.12, 9.54, 6.72, 2.25, 0.94)}
MBT = {"MBON18": (1.8, 2.7, 35.1, 19.1), "MBON11": (5.8, 4.9, 63.0, 37.3), "MBON06": (7.9, 7.7, 39.0, 27.5)}
of = lambda t: (ty == t) | np.char.startswith(ty, t + "_")
def two(m, s, floor=1.): s = max(s, floor / 2); return (m - 2 * s, m + 2 * s)
def half(m): return tuple(sorted((m / 2, m * 2)))
def main():
    m, p = build(4); base = p.frame(); g = np.array(p.glom); n_orn = len(p.orn); C, X = {}, []
    def add(name, x): C[name] = len(X); X.append(x)
    add("rest", base)
    for k, (r, s) in OLS.items():
        for a in (10, 30, 100): x = base.copy(); x[:n_orn] += a * ((g == k) & (p.rest > 0)); add(f"olsen {k} {a}", x)
    for o, d in ODOR.items(): x = base.copy(); x[:n_orn] += np.array([d.get(k, 0.) for k in g]) * (p.rest > 0); add(o, x)
    orn_side = sd[np.asarray(p.orn)]
    for s in ("left", "right"): x = base.copy(); x[:n_orn] += 30. * ((orn_side == s) & (p.rest > 0) & np.asarray(p.antennal)); add("one " + s, x)
    for s, a in (("left", 60), ("right", -60)): add("wind " + s, p.frame((0., 0.), math.radians(a)))
    X = np.stack(X, 1); HEAD = [2 * np.pi * (2 * k + .5) / 16 for k in range(8)]; HC = [(None, 0.), (45, 0.), (-45, 0.), (45, .135)]
    XH = np.stack([p.frame((s, s), None if a is None else math.radians(a)) for a, s in HC for h in HEAD], 1); B = np.stack([50 * np.maximum(0, np.cos(ph - h)) for c in HC for h in HEAD], 1).astype(np.float32); out = {}
    for lab in ARGS:
        m.load_state_dict(torch.load(FILES[lab[0]].format(lab[1:]), map_location="cpu", weights_only=True))
        net = Batch(m, p, X.shape[1]); net.step(X, 160); R = net.step(X, 40); net = Batch(m, p, XH.shape[1], (epg, B)); net.step(XH, 160); H = net.step(XH, 40); rows = []
        r = lambda q, c="rest": float(R[q, C[c]].mean()); d = lambda q, c: r(q, c) - r(q)
        def row(stage, name, value, rng, kind, fitted): rows.append(dict(stage=stage, name=name, value=float(value), lo=float(rng[0]), hi=float(rng[1]), ok=bool(rng[0] <= value <= rng[1]), kind=kind, fitted=lab[0] in fitted))
        for k, (a, s) in OLS.items():
            q = (kl == "ALPN") & np.char.startswith(ty, k + "_")
            for x in (10, 30, 100): row("first smell relay", f"{k} at {x}", d(q, f"olsen {k} {x}"), half(a * x**1.5 / (x**1.5 + s**1.5)), "factor 2", "RFNW")
        for k, v in FRE.items():
            q = of("LH" + k); row("lateral horn", k + " rest", r(q), two(v[0], v[1]), "2 SD", "RFNW"); row("lateral horn", k + " hexenal", d(q, "E2-hexenal"), two(v[2], v[3]), "2 SD", "RFNW"); row("lateral horn", k + " geranyl", d(q, "geranyl acetate"), two(v[4], v[5]), "2 SD", "RFNW")
        for k, v in MBT.items(): q = of(k); row("memory output", k + " rest", r(q), two(v[0], v[1]), "2 SD", "RFNW"); row("memory output", k + " odor", np.mean([r(q, o) for o in VRO]), two(v[2], v[3]), "2 SD", "RFNW")
        kc = kl == "Kenyon_Cell"; D = np.stack([R[kc, C[o]] - R[kc, 0] for o in ODOR], 1)
        row("memory cells", "rest", r(kc), (0, .9), "2 SD", "RFNW"); row("memory cells", "share answering", 100 * (D > 1).mean(), (0.01, 16), "2 SD", "RFNW")
        row("memory cells", "spikes per 1 s odor, answering cells", D[D > 1].mean() if (D > 1).any() else 0, (0.5, 10.9), "2 SD", "W")
        q = of("LAL138"); row("wind cells", "LAL138 rest", r(q), two(31, 12.6), "2 SD", "FNW")
        row("wind cells", "LAL138 far side", (d(q & (sd == "right"), "wind left") + d(q & (sd == "left"), "wind right")) / 2, (4, 35), "range of cells", "FNW"); row("wind cells", "LAL138 near side", (d(q & (sd == "left"), "wind left") + d(q & (sd == "right"), "wind right")) / 2, (-23, 1), "range of cells", "FNW")
        for t, v, f in (("PFNa", 17, "FNW"), ("PFNd", 4, ""), ("PFNv", 2, "")):
            q = of(t); row("wind cells", t + " strongest wind change", max(abs(d(q & (sd == a), "wind " + b)) for a, b in (("left", "left"), ("left", "right"), ("right", "left"), ("right", "right"))), half(v), "factor 2", f)
        for t, a, s in (("ER1", 4.5, 1.7), ("ER3a", 5.2, 2.7)): row("wind cells", t + " rest", r(of(t)), two(a, s), "2 SD", "FNW")
        e = np.array([R[epg[EG == k], 0].mean() for k in sorted(set(EG))]); row("compass", "EPG: strongest group over mean, nothing forced", e.max() / max(e.mean(), .1) if e.max() > 2 else 0, (1.5, 99), "there is one peak", "")
        sw = lambda t, c: np.ptp(H[np.char.startswith(ty, t)][:, 8 * c:8 * c + 8], 1).mean(); ex = lambda t, c, f: f(H[np.char.startswith(ty, t)][:, 8 * c:8 * c + 8], 1).mean()
        row("steering", "PFL3 lowest", ex("PFL3", 0, np.min), (0, 4.5), "2 SD", "NW"); row("steering", "PFL3 highest", ex("PFL3", 0, np.max), two(50.6, 14.2), "2 SD", "NW"); row("steering", "PFL3 swing", sw("PFL3", 0), two(49.7, 14.), "2 SD", "NW")
        row("steering", "PFL2 lowest", ex("PFL2", 0, np.min), half(4), "factor 2", "NW"); row("steering", "PFL2 highest", ex("PFL2", 0, np.max), half(12), "factor 2", "NW")
        for t in ("hDeltaK", "PFG"): row("fan-shaped body", t + " peak, wind over none", sw(t, 1) / max(sw(t, 0), .1) if sw(t, 1) > 1 else 0, (1.02, 99), "direction only", "NW"); row("fan-shaped body", t + " peak, smell+wind over wind", sw(t, 3) / max(sw(t, 1), .1) if sw(t, 3) > 1 else 0, (1.02, 99), "direction only", "NW")
        q = ty == "DNa02"; a = ty == "DNa01"; L, Rr = sd == "left", sd == "right"; row("turn cells", "DNa02 rest", r(q), two(19, 10), "2 SD", "RFNW")
        for t, i, c in (("DNa02", (4, 24), (-5, 11)), ("DNa01", (-5, 15), (-15, 5))):
            q = ty == t; row("turn cells", t + " same-side smell", (d(q & L, "one left") + d(q & Rr, "one right")) / 2, i, "2 SD", "RFNW"); row("turn cells", t + " other-side smell", (d(q & Rr, "one left") + d(q & L, "one right")) / 2, c, "2 SD", "RFNW")
        out[lab] = rows; (OUT / f"s2_{lab[0]}.json").write_text(json.dumps({k: v for k, v in out.items() if k[0] == lab[0]})); st = list(dict.fromkeys(x["stage"] for x in rows))
        print(lab, {s: f"{sum(x['ok'] for x in rows if x['stage'] == s)}/{sum(x['stage'] == s for x in rows)}" for s in st}, "FC2 swing %.1f (no verdict)" % sw("FC2", 1), flush=True)
main()
