"""At most four whole-brain processes at once on this PC, shared by every script and helper.

A process that builds a whole brain first takes one of ``MAX_SLOTS`` slot files (an OS file
lock, released automatically when the process ends, even on a crash). It also waits while
fewer than ``MIN_FREE_GB`` of memory are free, while other large Python processes already
fill the slots (runs started without a slot, such as an older job queue), and while the hold
file exists (set by hand to keep a batch's machine to itself).

Slots live outside the project so every git worktree shares them. ``FLY_BRAIN_SLOTS=0``
turns this off (unit tests use tiny synthetic brains).
"""

import os
import sys
import time
from pathlib import Path

SLOT_DIR = Path.home() / ".cache/fly-reembodiment/brain-slots"
HOLD_FILE = SLOT_DIR / "HOLD"
MAX_SLOTS = 4
MIN_FREE_GB = 16.0
HEAVY_GB = 1.5  # a Python process this large is a whole-brain run
_held = []  # open, locked slot files; kept for the life of the process


def _heavy_pids() -> set:
    import psutil

    me = os.getpid()
    pids = set()
    for p in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            name = (p.info["name"] or "").lower()
            mem = p.info["memory_info"]
            if p.info["pid"] != me and name.startswith("python") and mem.rss > HEAVY_GB * 2**30:
                pids.add(p.info["pid"])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return pids


def _free_gb() -> float:
    import psutil

    return psutil.virtual_memory().available / 2**30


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


def _slots() -> tuple[list, set]:
    """Free slot files (locked by us now) and the PIDs holding the others."""
    free, holders = [], set()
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
    return free, holders


def acquire_brain_slot(label: str = "", poll_s: float = 15.0, log=print) -> None:
    """Block until this process may run a whole brain; idempotent within a process."""
    if _held or os.environ.get("FLY_BRAIN_SLOTS") == "0":
        return
    SLOT_DIR.mkdir(parents=True, exist_ok=True)
    said = False
    while True:
        if not HOLD_FILE.exists() and _free_gb() >= MIN_FREE_GB:
            free, holders = _slots()
            unslotted = _heavy_pids() - holders
            mine = None
            if free and len(holders) + len(unslotted) < MAX_SLOTS:
                mine = free.pop(0)
            for handle in free:
                handle.close()
            if mine is not None:
                mine.seek(0)
                mine.truncate()
                note = f"{os.getpid()} {label} {' '.join(sys.argv)[:300]}\n"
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
