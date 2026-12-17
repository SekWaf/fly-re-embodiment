"""GPU benchmark: whole-CNS rate model forward and backward, wall seconds per simulated second."""
import sys, time, json
sys.path.insert(0, "src")
import torch
from fly_reembodiment.brain.ratemodel import load_wiring, RateBrain, cells
w = load_wiring(None)
m = RateBrain(w, dt=0.005)
rec = torch.from_numpy(cells(w, "DNa02")).cuda()
out = {"cells": m.n, "edges": int(w.W.nnz), "types": len(w.types)}
for B in (1, 8, 32):
    I = torch.full((m.n, B), 1.0, device="cuda")
    torch.cuda.synchronize(); t0 = time.perf_counter()
    with torch.no_grad():
        m(I, 250)
    torch.cuda.synchronize(); f = time.perf_counter() - t0
    torch.cuda.reset_peak_memory_stats(); t0 = time.perf_counter()
    r, tr = m(I, 80, record=rec)
    (tr.mean()).backward()
    torch.cuda.synchronize(); fb = time.perf_counter() - t0
    out[f"B{B}"] = {"forward wall s per sim s (dt 5 ms)": round(f*0.8, 3), "fwd+bwd wall s per sim s (0.4s run)": round(fb / 0.4, 3),
                    "peak GPU GB fwd+bwd": round(torch.cuda.max_memory_allocated() / 1e9, 2)}
    m.zero_grad(); print(json.dumps(out), flush=True)
json.dump(out, open("runs/rate-fit/bench.json", "w"), indent=1)
