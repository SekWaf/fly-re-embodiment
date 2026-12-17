"""Heat guard (2026-12-13, after the PC stopped twice during card work).
usage: guard.py LABEL command...   Logs card heat/power every 2 s to heat.csv (forced to disk, so a crash leaves evidence).
Waits for a cool card before starting, freezes the job at PAUSE C, lets it go on at RESUME C. Stops the job if the card cannot be read."""
import ctypes as C, os, subprocess, sys, time
from pathlib import Path
import psutil
PAUSE, RESUME, MEM_START = 87, 81, 4200   # C, C, MiB already used by others
LOG = Path(__file__).with_name("heat.csv")
nv = C.WinDLL("nvml.dll"); assert nv.nvmlInit_v2() == 0
dev = C.c_void_p(); assert nv.nvmlDeviceGetHandleByIndex_v2(0, C.byref(dev)) == 0
class Mem(C.Structure): _fields_ = [(k, C.c_ulonglong) for k in ("total", "free", "used")]
class Util(C.Structure): _fields_ = [("gpu", C.c_uint), ("mem", C.c_uint)]
def read():
    t, p, m, u = C.c_uint(), C.c_uint(), Mem(), Util()
    bad = nv.nvmlDeviceGetTemperature(dev, 0, C.byref(t)) | nv.nvmlDeviceGetMemoryInfo(dev, C.byref(m))
    try: busy = -1 if nv.nvmlDeviceGetUtilizationRates(dev, C.byref(u)) else u.gpu   # only logged; fails now and then while the card dozes (2026-12-15). Heat and memory must always be readable
    except OSError: busy = -1   # the driver crashed inside this call once (2026-12-16 23:19)
    if nv.nvmlDeviceGetPowerUsage(dev, C.byref(p)): p.value = 0
    if bad or not 0 < t.value < 130: raise RuntimeError("card reading failed")
    return t.value, p.value / 1000, busy, m.used / 2**20
label, cmd = sys.argv[1], sys.argv[2:]
f = open(LOG, "a", buffering=1)
if f.tell() == 0: f.write("time,job,state,temp_C,power_W,card_busy_pct,card_mem_MiB,cpu_pct,ram_pct\n")
def log(state, r):
    f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')},{label},{state},{r[0]},{r[1]:.1f},{r[2]},{r[3]:.0f},{psutil.cpu_percent():.0f},{psutil.virtual_memory().percent:.0f}\n"); f.flush(); os.fsync(f.fileno())
cool = 0
while cool < 5:   # 10 s of a cool card in a row
    r = read(); cool = cool + 1 if r[0] <= RESUME and r[3] < MEM_START else 0; log("waiting", r); time.sleep(2)
job = psutil.Popen(cmd, stdout=sys.stdout, stderr=sys.stderr, creationflags=subprocess.CREATE_NO_WINDOW)
def tree():
    try: return [job, *job.children(recursive=True)]
    except psutil.Error: return []
def each(act):
    for p in tree():
        try: getattr(p, act)()
        except psutil.Error: pass
frozen, held = False, []
try:
    while job.poll() is None:
        r = read()
        if r[0] >= PAUSE or frozen and r[0] > RESUME:
            frozen = True
            for p in tree():      # once per process (Windows counts freezes); repeated so late-started helpers freeze too
                if p not in held:
                    try: p.suspend(); held.append(p)
                    except psutil.Error: pass
        elif frozen:
            for p in held:
                try: p.resume()
                except psutil.Error: pass
            held.clear(); frozen = False
        log("frozen" if frozen else "running", r); time.sleep(2)
finally:
    if job.poll() is None: each("kill")
sys.exit(job.returncode if job.returncode is not None else 9)
