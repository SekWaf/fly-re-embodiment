"""Observation: switch on the same input cells as Lanz et al. 2026 did in living flies; does our hDeltaK answer in the recorded direction? Fly still, clean air, heading peak in; input cells +40 Hz for 2 s.
Recorded (mean +- SD, workbook): 65C03 cells incl. FB6A/D +2.55 +- 2.28 mV (slow excitation, n 15), ExR3 excitation, PFG excitation in some cells / inhibition in others, FB6M -4.01 +- 1.60 (n 5), FB5V -3.32 +- 3.02 mV (n 4). usage: lanz_push.py FILE..."""
import sys; LIST = sys.argv[1:]; sys.argv = ["s3_swap.py", "", "", "x"]
src = open("runs/brain-audit/s3_swap.py").read(); exec(src[:src.index("G = 0\n")].replace('SRC, HOST, NAME = sys.argv[1].split(","), sys.argv[2].split(","), sys.argv[3]; sys.argv', "sys.argv"))
st = lambda *t: np.flatnonzero(np.any([np.char.startswith(ty, k) for k in t], 0)); ARM = {"nothing": [], "FB6A+FB6D": st("FB6A", "FB6D"), "ExR3": st("ExR3"), "PFG": st("PFG"), "FB6M": st("FB6M"), "FB5V": st("FB5V")}; K = st("hDeltaK"); print({k: len(v) for k, v in ARM.items()}, "hDeltaK", len(K))
u = np.unique(np.concatenate([np.array(v, int) for v in ARM.values()])); n = len(ARM); h0 = np.repeat((50 * np.maximum(0, np.cos(ph - H[2])))[:, None], n, 1)
def go(hold):
    net = Batch(m, p, n, hold); f = np.tile(p.frame()[:, None], (1, n)); net.step(f, 80); R = 0
    for j in range(100): r = net.step(f); R = R + r / 40 if j >= 60 else R
    return R
for f in LIST:
    m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); b = go((epg, h0)); B = np.repeat(b[u, :1], n, 1)
    for i, v in enumerate(ARM.values()): B[np.isin(u, v), i] += 40
    r = go((np.r_[epg, u], np.concatenate([h0, B]))); d = r[K].mean(0); print(f[-6:-3], "hDeltaK mean Hz at rest", d[0].round(1), "| change when switched on:", {k: round(float(d[i] - d[0]), 1) for i, k in enumerate(ARM) if i}, flush=True)
