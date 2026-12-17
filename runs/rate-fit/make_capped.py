"""fit3_capped.py = fit3.py with the same maths, but conditions run in small chunks with rests between them, so the job
stays under half of the graphics card (owner 2026-12-12: "it shouldn't take more than 50% of computer resource")."""
s = open("runs/rate-fit/fit3.py", encoding="utf-8").read()
def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a); s = s.replace(a, b)
rep('dev = "cuda"\n', '''dev = "cuda"
sys.path.insert(0, "runs/rate-fit")
from governor import throttle, MEM_FRACTION
torch.cuda.set_per_process_memory_fraction(MEM_FRACTION)
CHUNK = 12
''')
rep("m = RateBrain(w, dt=0.005, scale=1.0, pre_gain=True, norm_in=True)", "m = throttle(RateBrain(w, dt=0.005, scale=1.0, pre_gain=True, norm_in=True))")
rep("def losses(R):", '''def run_all(clamp):   # no gradient: every condition, chunk by chunk
    out = []
    with torch.no_grad():
        for a in range(0, clamp.shape[1], CHUNK):
            c = clamp[:, a:a + CHUNK]
            r, _ = m(torch.zeros(m.n, c.shape[1], device=dev), 80, clamp=(clamp_idx, c), avg_last=20)
            out.append(r)
    return torch.cat(out, 1)

def losses(R):''')
rep("    R, _ = m(I0, 80, clamp=(clamp_idx, clamp_fit), avg_last=20)\n    L = losses(R); total", '''    R = run_all(clamp_fit).requires_grad_(True)
    L = losses(R); total''')
rep("total.backward(); torch.clamp = _clamp;", '''total.backward()   # dL/dR plus the direct parameter terms
    for a in range(0, B, CHUNK):   # then push dL/dR back through the brain, chunk by chunk
        r, _ = m(I0[:, a:a + CHUNK], 80, clamp=(clamp_idx, clamp_fit[:, a:a + CHUNK]), avg_last=20)
        r.backward(R.grad[:, a:a + CHUNK]); del r
    torch.clamp = _clamp;''')
rep("    R, _ = m(I0, 80, clamp=(clamp_idx, clamp_fit), avg_last=20)\n    rest = R[:, 0]\n    fitq", "    R = run_all(clamp_fit)\n    rest = R[:, 0]\n    fitq")
rep('''    H, _ = m(torch.zeros(m.n, len(ho), device=dev), 80,
             clamp=(clamp_idx, torch.tensor(np.stack([h[1] for h in ho], 1), dtype=torch.float32, device=dev)), avg_last=20)''',
 "    H = run_all(torch.tensor(np.stack([h[1] for h in ho], 1), dtype=torch.float32, device=dev))")
open("runs/rate-fit/fit3_capped.py", "w", encoding="utf-8").write(s)
