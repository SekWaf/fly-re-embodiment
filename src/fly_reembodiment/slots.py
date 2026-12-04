"""At most four whole-brain processes at once on this PC, shared by every script and helper.

A process that builds a whole brain first takes one of ``MAX_SLOTS`` slot files (an OS file
lock, released automatically when the process ends, even on a crash). It also waits while
fewer than ``MIN_FREE_GB`` of memory are free, while other large Python processes already
fill the slots (runs started without a slot, such as an older job queue), and while the hold
file exists (set by hand to keep a batch's machine to itself). Children of slot holders
(such as a vision-model worker) never count as extra runs. A new slot is given out at most
every ``STAGGER_S`` seconds, because loading a brain briefly needs much more memory than the
memory check can see in advance. On Windows, check remaining commit as well as physical memory.
Messages go to stderr.

Slots live outside the project so every git worktree shares them. ``FLY_BRAIN_SLOTS=0``
turns this off (unit tests use tiny synthetic brains). A batch can set
``FLY_BRAIN_MAX_CONCURRENT`` to a lower process limit while using the same shared slots.
"""

import math
import os
import sys
import time
from pathlib import Path

SLOT_DIR = Path.home() / ".cache/fly-reembodiment/brain-slots"
HOLD_FILE = SLOT_DIR / "HOLD"
MAX_SLOTS = 4
MIN_FREE_GB = 16.0
HEAVY_GB = 1.5  # a Python process this large is a whole-brain run
STAGGER_S = 60.0  # minimum time between two slots being taken
_held = []  # open, locked slot files; kept for the life of the process


def _heavy_pids(holders: set = frozenset()) -> set:
    """Large Python processes that are not this one and not a slot holder's child."""
    import psutil

    me = os.getpid()
    pids = set()
    for p in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            name = (p.info["name"] or "").lower()
            mem = p.info["memory_info"]
            if p.info["pid"] == me or not name.startswith("python"):
                continue
            if mem.rss <= HEAVY_GB * 2**30:
                continue
            if any(a.pid in holders or a.pid == me for a in p.parents()):
                continue
            pids.add(p.info["pid"])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return pids


def _free_gb() -> float:
    import psutil

    available = psutil.virtual_memory().available
    if sys.platform == "win32":
        available = min(available, _windows_commit_available())
    return available / 2**30


def _windows_commit_available() -> int:
    import ctypes

    class MemoryStatus(ctypes.Structure):
        _fields_ = [
            ("length", ctypes.c_uint32),
            ("load", ctypes.c_uint32),
            ("total_physical", ctypes.c_uint64),
            ("available_physical", ctypes.c_uint64),
            ("total_commit", ctypes.c_uint64),
            ("available_commit", ctypes.c_uint64),
            ("total_virtual", ctypes.c_uint64),
            ("available_virtual", ctypes.c_uint64),
            ("reserved", ctypes.c_uint64),
        ]

    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    query = ctypes.WinDLL("kernel32", use_last_error=True).GlobalMemoryStatusEx
    query.argtypes = [ctypes.POINTER(MemoryStatus)]
    query.restype = ctypes.c_int
    if not query(ctypes.byref(status)):
        raise ctypes.WinError(ctypes.get_last_error())
    return int(status.available_commit)


LOCK_AT = 2**20  # lock one byte far past the text, so the owner's PID stays readable


def _lock(handle) -> bool:
    handle.seek(LOCK_AT)
    try:
        if sys.platform == "win32":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.lockf(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB, 1, LOCK_AT)
    except OSError:
        return False
    return True


def _slots() -> tuple[list, set, float]:
    """Free slot files (locked by us now), the PIDs holding the others, and when the most
    recent of those was taken (seconds since the epoch, 0 if unknown)."""
    free, holders, newest = [], set(), 0.0
    for index in range(MAX_SLOTS):
        handle = (SLOT_DIR / f"slot{index}.lock").open("a+b")
        if _lock(handle):
            free.append(handle)
            continue
        handle.seek(0)
        text = handle.read(64).decode(errors="replace").split()
        handle.close()
        if text and text[0].isdigit():
            holders.add(int(text[0]))
        else:
            holders.add(-index - 1)  # held, PID not written yet
            newest = time.time()
        if len(text) > 1:
            try:
                newest = max(newest, float(text[1]))
            except ValueError:
                pass
    return free, holders, newest


def _stderr(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def acquire_brain_slot(
    label: str = "", poll_s: float = 15.0, log=_stderr, *, min_free_gb: float = MIN_FREE_GB,
) -> None:
    """Wait for a shared slot and memory headroom. An explicit single worker can use a lower floor."""
    if _held or os.environ.get("FLY_BRAIN_SLOTS") == "0":
        return
    max_concurrent = int(os.environ.get("FLY_BRAIN_MAX_CONCURRENT", MAX_SLOTS))
    if not 1 <= max_concurrent <= MAX_SLOTS:
        raise ValueError(f"FLY_BRAIN_MAX_CONCURRENT must be between 1 and {MAX_SLOTS}")
    if not math.isfinite(min_free_gb) or min_free_gb <= 0:
        raise ValueError("min_free_gb must be positive and finite")
    if min_free_gb < MIN_FREE_GB and max_concurrent != 1:
        raise ValueError("A smaller memory threshold requires a single worker")
    SLOT_DIR.mkdir(parents=True, exist_ok=True)
    said = False
    while True:
        if not HOLD_FILE.exists() and _free_gb() >= min_free_gb:
            free, holders, newest = _slots()
            unslotted = _heavy_pids(holders) - holders
            mine = None
            settled = time.time() - newest >= STAGGER_S
            if free and settled and len(holders) + len(unslotted) < max_concurrent:
                mine = free.pop(0)
            for handle in free:
                handle.close()
            if mine is not None:
                mine.seek(0)
                mine.truncate()
                note = f"{os.getpid()} {time.time():.0f} {label} {' '.join(sys.argv)[:300]}\n"
                mine.write(note.encode())
                mine.flush()
                _held.append(mine)
                if said:
                    log(f"brain slot taken {label}".strip())
                return
        if not said:
            log(f"waiting for a brain slot {label}".strip())
            said = True
        time.sleep(poll_s)
