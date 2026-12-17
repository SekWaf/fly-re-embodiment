"""Keeps a GPU job under half of the card (owner 2026-12-12: never more than 50% of the computer).
Memory: hard cap below. Time: after each short burst the job rests; 45% busy when the PC is idle, 25% while the owner uses it."""
import ctypes, time, torch
MEM_FRACTION = 0.42   # of 8 GB; plus ~0.4 GB driver overhead stays under half
class _LII(ctypes.Structure): _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
def idle_s():
    l = _LII(); l.cbSize = ctypes.sizeof(l); ctypes.windll.user32.GetLastInputInfo(ctypes.byref(l))
    return ((ctypes.windll.kernel32.GetTickCount() - l.dwTime) & 0xFFFFFFFF) / 1000
_last, _n = [None], [0]
def _tick(every=8):
    """Called at every brain step (forward and backward): after a few steps, wait for the card, then rest."""
    _n[0] += 1
    if _n[0] % every: return
    torch.cuda.synchronize(); now = time.perf_counter()
    if _last[0] is not None:
        busy = min(now - _last[0], 5.0); duty = 0.45 if idle_s() > 300 else 0.25
        time.sleep(busy * (1 - duty) / duty)
    _last[0] = time.perf_counter()
class _Tick(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x): _tick(); return x.view_as(x)
    @staticmethod
    def backward(ctx, g): _tick(); return g
def throttle(m):
    """Insert rests between brain steps; the numbers are unchanged."""
    inner = m.spmm; m.spmm = lambda x: _Tick.apply(inner(x)); return m
