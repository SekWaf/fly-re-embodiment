"""Launch from project root with .venv python; append torch's environment last."""

import os
import sys
from pathlib import Path

for name in (
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "BLIS_NUM_THREADS",
):
    os.environ[name] = "1"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if Path.cwd() != ROOT:
    raise RuntimeError("Run from the astra63 root")
sys.path[:0] = [str(HERE), str(ROOT / "src"), str(ROOT / "runs/rate-fit")]
sys.path.append(str(ROOT.parents[2] / ".venv-gpu/Lib/site-packages"))
# Only the sealed round-three worker processes use an isolated output root.
# The filename is a fresh manifest identifier, never a caller-supplied path.
if batch_id := os.environ.get("ASTRA63_SEAL3"):
    if len(batch_id) != 32 or any(c not in "0123456789abcdef" for c in batch_id):
        raise ValueError("Invalid seal identifier")
    HERE = HERE / "seal3" / batch_id
    if not (HERE / "calibration.json").is_file():
        raise RuntimeError("Uninitialized seal")
import torch

from fly_reembodiment.brain.ratemodel import RateBrain, load_wiring
from fly_reembodiment.rate_loop import STEP, Ports

torch.set_num_threads(1)
torch.set_num_interop_threads(1)


def build(device, wind_hz, *, compact=False):
    if device == "cuda":
        from governor import MEM_FRACTION, throttle

        torch.cuda.set_per_process_memory_fraction(
            min(MEM_FRACTION, 0.095) if compact else MEM_FRACTION
        )
    w = load_wiring("left_orns+even")
    model = RateBrain(
        w, device=device, dt=STEP, scale=1.0, pre_gain=True, norm_in=True, inference_only=compact
    )
    if device == "cuda":
        throttle(model)
    model.log_scale.requires_grad_(False)
    return model, Ports(w, wind_hz)


def exclusive(func):
    """Serialize governor-paced GPU bursts even across two compact inference workers."""
    import functools
    import msvcrt
    import time

    @functools.wraps(func)
    def run(*args, **kwargs):
        with (HERE / "compact.lock").open("a+b") as lock:
            while True:
                try:
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    time.sleep(0.1)
            result = func(*args, **kwargs)
            torch.cuda.synchronize()
            return result

    return run


def omit_cpu_gap(start):
    """A CPU-only interval following a synchronized readback isn't GPU load.
    Retain governor's accounting for all other work, including the initial step.
    """
    import time

    import governor

    if governor._last[0] is not None:
        governor._last[0] += max(0.0, time.perf_counter() - start)


def checkpoint(variant, seed):
    if variant == "v4":
        return ROOT / f"runs/rate-fit/results_v4/seed{seed}.pt"
    return HERE / variant / f"seed{seed}.pt"


def restore(model, variant, seed):
    model.load_state_dict(
        torch.load(checkpoint(variant, seed), map_location=model.bias.device, weights_only=True)
    )
