"""smell-wind-trace-PLAN.md: keep every brain cell's firing in steady wind, with and without vinegar, from the same state. usage (through with_ring.py): sw_trace.py FILE..."""
import sys; FILES_ = sys.argv[1:]; sys.argv = ["tw_on.py", "x"]
src = open("runs/brain-audit/tw_on.py").read(); exec(src[:src.index("res = {};")])
WIN = (slice(0, 17), slice(17, 50), slice(50, 100)); sup = w.table.superclass.fillna("").astype(str).to_numpy()
KEEP = np.flatnonzero(~np.isin(sup, ["ol_intrinsic", "ol_sensory"])); print("cells kept", len(KEEP), flush=True)
for f in FILES_:
    lab = f.split("/")[-1][:-3]; to = OUT / f"sw_{lab}.npz"
    if to.exists(): print(lab, "already there", flush=True); continue
    m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); A = np.zeros((2, 3, len(KEEP), n), np.float32)
    for a, b in CUT:
        net = common.Batch(m, p, b - a, (e, pk[:, a:b])); net.step(np.tile(p.frame()[:, None], (1, b - a)), 80)
        for j in range(100): net.step(UN[0.][j][:, a:b])
        for i, s in enumerate((0., .135)):
            q = copy.copy(net); R = [0, 0, 0]
            for j in range(100):
                r = q.step(UN[s][100 + j][:, a:b])[KEEP]; k = next(k for k, v in enumerate(WIN) if v.start <= j < v.stop); R[k] = R[k] + r / (WIN[k].stop - WIN[k].start)
            A[i, :, :, a:b] = np.stack(R)
    np.savez_compressed(to, A=A.astype(np.float16), keep=KEEP); print(lab, "saved", flush=True)
print("SW DONE", flush=True)
