"""Shared pieces for the signal audit (docs/tracks/signal-audit-PLAN.md). Processor unless BRAIN_DEVICE=cuda (then only through the heat guard)."""
import sys, os, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "runs/astra63"); DEVICE = os.environ.get("BRAIN_DEVICE", "cpu")
if DEVICE == "cuda": sys.path.insert(0, "runs/rate-fit")
import runtime as rt
import numpy as np, torch
from pathlib import Path
HERE = Path("runs/brain-audit"); OUT = HERE / "out"
SEEDS = (31, 32, 33, 34)
def weights(brain, seed):
    """R = recordings only (v4); T = the same parent, taught (Astra round 3 'ja')."""
    f = {"R": f"runs/rate-fit/results_v4/seed{seed}.pt", "T": f"runs/astra63/dev3/ja{seed}.pt"}.get(brain) or brain.format(seed)
    return torch.load(f, map_location="cpu", weights_only=True)
def build(threads=4):
    torch.set_num_threads(threads)
    return rt.build(DEVICE, 15.0, compact=True)
class Batch:
    """n independent copies of one brain, stepped together."""
    def __init__(self, m, p, n, hold=None):
        self.m, self.p, self.v, self.n, self.hold = m, p, None, n, hold
        self.idx = torch.as_tensor(p.inputs, device=DEVICE); self.zero = torch.zeros(m.n, n, device=DEVICE)
    @torch.no_grad()
    def step(self, X, steps=4):
        """X: (inputs, n) Hz. Returns mean rates of every cell (cells, n)."""
        idx, x = self.idx, torch.as_tensor(np.asarray(X, np.float32), device=DEVICE)
        if self.hold is not None:   # (cells, (cells, n) rates): forced cells, test D only
            idx = torch.cat([idx, torch.as_tensor(self.hold[0], device=DEVICE)]); x = torch.cat([x, torch.as_tensor(self.hold[1].astype(np.float32), device=DEVICE)])
        r, _, self.v = self.m(self.zero, steps, clamp=(idx, x), avg_last=steps, voltage=self.v, return_voltage=True)
        return r.cpu().numpy()
