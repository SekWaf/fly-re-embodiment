"""Where does each fan-shaped-body peak point? Heading peak at 8 headings x wind (none, 0, +-45, +-90, 135) x clean/vinegar, held still. For a column-arranged type: phase and size of its first harmonic over columns,
relative to the heading peak. A cell group that carries 'the wind comes from there' must shift with the wind angle 1:1; one that only repeats the heading stays at 0.
Column phase from the wiring: the midpoint between left and right steering cells' glomerulus phase (2 x 22.5 deg per column). usage (card.sh): nav_phase.py LABEL=FILE ..."""
import sys; ARGS = sys.argv[1:]; sys.argv = sys.argv[:1]
import math, re, json
from common import *
from h_compass import ph, epg, ty, w, pos
ins = w.table.instance.fillna("").to_numpy(str); sd = w.side; U = 2 * np.pi / 16
def column(s): m = re.search(r"_C(\d+)", s); return int(m[1]) if m else None
def glom(s): m = re.search(r"_([LR]\d)_", s); return m[1] if m else None
pf = [i for i in np.flatnonzero(ty == "PFL3") if "irreg" not in ins[i]]; off = {}
for i in pf: off.setdefault(sd[i], []).append(((pos[glom(ins[i])] + 2 * column(ins[i])) % 16))
print("steering cells, glomerulus phase + 2 x column (16ths):", {k: sorted(v) for k, v in off.items()})
cphase = lambda c: ((5.5 - 2 * c) % 16) * U
def colph(i, n=9): c = column(ins[i]); return None if c is None else cphase(c if n == 9 else 1 + (c - 1) * 8 / 11)
G = {}
for t, n in (("hDeltaK", 12), ("hDeltaC", 12), ("hDeltaB", 12), ("FC2A", 9), ("FC2B", 9), ("FC2C", 9), ("PFNa", 9), ("PFL3", 9)):
    q = [i for i in np.flatnonzero(ty == t) if column(ins[i]) and ("irreg" not in ins[i])]; G[t] = (np.array(q), np.array([colph(i, n) for i in q]))
if __name__ == "__main__":
    m, p = build(4); H = [2 * np.pi * k / 8 for k in range(8)]; WA = (None, 0, 45, -45, 90, -90, 135); FULL = [(h, a, s) for s in (0., .135) for a in WA for h in H]
    b = np.stack([50 * np.maximum(0, np.cos(ph - h)) for h, a, s in FULL], 1); X = np.stack([p.frame((s, s), None if a is None else math.radians(a)) for h, a, s in FULL], 1)
    for arg in ARGS:
        lab, f = arg.split("=", 1); m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); R = []
        for part in np.array_split(np.arange(len(FULL)), 4):
            net = Batch(m, p, len(part), (epg, b[:, part])); net.step(X[:, part], 160); R.append(net.step(X[:, part], 40))
        R = np.concatenate(R, 1); print("==", lab)
        for t, (q, c) in G.items():
            z = (R[q] * np.exp(1j * c)[:, None]).sum(0) * 2 / len(q); z = z * np.exp(-1j * np.array([h for h, a, s in FULL])); z = z.reshape(2, len(WA), 8).mean(2)
            print(f"{t:8s} size Hz / direction relative to heading, deg;", "; ".join(("smell " if s else "clean ") + " ".join(f"{a}:{abs(z[s, k]):.1f}/{math.degrees(np.angle(z[s, k])):.0f}" for k, a in enumerate(WA)) for s in (0, 1)), flush=True)
