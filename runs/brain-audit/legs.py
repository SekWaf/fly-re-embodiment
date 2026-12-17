"""Step 1a: the same decoder, with the drive difference taken from the measured table (s1_table.py) instead of one straight line. Nothing else changes; the file in src/ is not touched."""
import json, math
import numpy as np
from pathlib import Path
from fly_reembodiment.rate_loop import Effectors, Orders, Counts, DT
from fly_reembodiment import motor
OUT = Path("runs/brain-audit/out")
class Table:
    def __init__(self, stationary):
        rows = json.loads((OUT / "s1_table.json").read_text()); self.fwd = sorted({r["fwd"] for r in rows}); self.curves = []
        st = stationary; self.curves.append((np.array(st["yaw_deg_s"]), np.array(st["drive_difference"])))
        for f in self.fwd:
            D = sorted({r["dif"] for r in rows}); y = [np.mean([r["yaw"] * r["sign"] for r in rows if r["fwd"] == f and r["dif"] == d]) if d else 0. for d in D]
            y = np.maximum.accumulate(np.maximum(y, 0)); keep = [0] + [i for i in range(1, len(D)) if y[i] > y[i - 1] + 1e-6]
            self.curves.append((y[keep], np.array(D)[keep]))
        self.f = np.array([0.] + self.fwd)
    def difference(self, request, forward):
        d = [np.interp(abs(request), y, x) for y, x in self.curves]; return float(np.interp(forward, self.f, d))
class CalibratedEffectors(Effectors):
    def __init__(self, p, calibration): super().__init__(p, calibration); self.table = Table(self.stationary)
    def decode(self, rates, t, *, cut_yaw=False):
        o = super().decode(rates, t, cut_yaw=cut_yaw)
        if cut_yaw: return o
        req, f = self.turn.filtered, self.speed.forward; c = self.speed.actuator_curve   # same drive as the original decoder uses, after its speed curve
        if c is not None and 0. < f < c["actuator_drive"][-1]: f = float(np.interp(c["speed_mm_s"][-1] * f / c["actuator_drive"][-1], c["speed_mm_s"], c["actuator_drive"]))
        d = self.table.difference(req, f); outer = max(f, min(1.5, d / 2)); inner = max(-1.5, outer - d)
        return Orders((inner, outer) if req >= 0 else (outer, inner), o.extension, o.pitch, o.eat)
