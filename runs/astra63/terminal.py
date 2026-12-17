"""Terminal MBON calibration using time-resolved, pre-clipping currents. Training data only."""

from runtime import HERE, build, exclusive, omit_cpu_gap, torch

# isort: split
import json
import sys
import time

import numpy as np
from rapid import state
from retention import library


class Terminal:
    def __init__(self, mild=False, boost=1.35):
        self.boost = boost
        self.full = False
        self.mild = mild
        self.m, self.p = exclusive(build)("cuda", 15.0, compact=True)
        self.e = e = library(self.m, self.p)
        self.rows = torch.cat(list(e["MBI"].values()))
        self.ids = {
            k: torch.unique(self.m.type_index[v]).cpu().numpy() for k, v in e["MBI"].items()
        }
        self.col = [0, *[e["odor_c"][k] for k in e["VRO"]]]
        self.done = None
        self.kc = (
            torch.unique(self.m.type_index[np.isin(self.p.typ, ["KCab-c", "KCab-m"])]).cpu().numpy()
        )

    @exclusive
    @torch.no_grad()
    def collect(self, s):
        if self.done:
            omit_cpu_gap(self.done)
        m = self.m
        e = self.e
        m.load_state_dict(s)
        ix = e["clamp_idx"]
        x = e["clamp_fit"] if self.full else e["clamp_fit"][:, self.col]
        g = m.log_gain.exp()[m.type_index, None]
        b = m.bias[m.type_index, None]
        o = m.log_out.exp()[m.type_index, None]
        v = torch.zeros(m.n, x.shape[1], device=x.device)
        trace = []
        total = 0
        for j in range(80):
            r = v.clamp(0, 200)
            r[ix] = x
            v = v + 0.25 * (-v + b + g * m.spmm(o * r))
            if j >= 60:
                trace.append(v[self.rows][:, self.col] if self.full else v[self.rows])
                if self.full:
                    total = total + v.clamp(0, 200) / 20
        torch.testing.assert_close(r[ix], x)
        if self.full:
            total[ix] = x
            self.losses = {k: float(v) for k, v in e["losses"](total).items()}
        data = torch.stack(trace).cpu().numpy().astype(float)
        self.done = time.perf_counter()
        return data

    def update(self, s, trace):
        loss = 0.0
        row = 0
        changes = {}
        f = 1.0 - 0.75 ** np.arange(61, 81)[:, None, None]
        for key, (base, sd, ev, esd) in self.e["MBT"].items():
            ids = self.ids[key]
            assert len(ids) == 1
            count = len(self.e["MBI"][key])
            V = trace[:, row : row + count]
            row += count
            avg = V.clip(0, 200).mean((0, 1))
            r = avg[0]
            y = avg[1:].mean()
            loss += ((r - base) / sd) ** 2 + ((y - ev) / esd) ** 2
            gain = float(s["log_gain"][ids].exp().item())
            bias = float(s["bias"][ids].item())
            current = (V - f * bias) / gain
            # Fit the full mean of clipped samples, not the clipped mean current.
            A = np.geomspace(0.1, 500, 256)
            z = current[None] * A[:, None, None, None]
            lo = -z[:, :, :, 0].max((1, 2)) - 2
            hi = -z[:, :, :, 0].min((1, 2)) + 210
            for _ in range(32):
                mid = (lo + hi) * 0.5
                up = (z[:, :, :, 0] + mid[:, None, None] * f[:, :, 0]).clip(0, 200).mean(
                    (1, 2)
                ) < base
                lo = np.where(up, mid, lo)
                hi = np.where(up, hi, mid)
            pred = (z[:, :, :, 1:] + mid[:, None, None, None] * f).clip(0, 200).mean((1, 2, 3))
            objective = ((pred - ev) / esd) ** 2 + 0.0005 * (
                np.log(A / gain) ** 2 + (mid / 100.0) ** 2
            )
            if self.full:
                objective += (
                    0.003 * ((A / 100.0) ** 2 + (mid / 100.0) ** 2)
                    + np.maximum(0, (A - 250) / 25) ** 2
                    + np.maximum(0, (abs(mid) - 350) / 35) ** 2
                )
            elif self.mild:
                objective += (
                    0.01 * ((A / 100.0) ** 2 + (mid / 100.0) ** 2)
                    + np.maximum(0, (A - 150) / 15) ** 2
                    + np.maximum(0, (abs(mid) - 200) / 20) ** 2
                )
            i = np.argmin(objective)
            changes[key] = [float(q) for q in (r, y, gain, bias, A[i], mid[i], pred[i])]
        return loss / 6.0, changes

    def run(self, name, out):
        s = state(name)
        best = 1e30
        hist = []
        weights = None
        initial = s["log_out"].clone()
        initial_gain = s["log_gain"].clone()
        if self.mild:
            s["log_gain"][self.kc] += float(np.log(self.boost))
        for j in range(7):
            trace = self.collect(s)
            loss, changes = self.update(s, trace)
            print(name, j, round(loss, 4), np.round(list(changes.values()), 2).tolist(), flush=True)
            hist.append({"loss": loss, "columns": changes})
            if loss < best:
                best = loss
                weights = {k: v.clone() for k, v in s.items()}
            if loss < 0.006:
                break
            for key, (r, y, g, b, g2, b2, pred) in changes.items():
                ids = self.ids[key]
                step = 1.0 if j == 0 else 0.7
                # preserve affine relation between current and threshold during damping
                delta = float(np.log(g2 / g)) * step
                s["log_gain"][ids] += delta
                s["bias"][ids] = float(g * np.exp(delta) * ((1 - step) * b / g + step * b2 / g2))
                s["log_out"][ids] = initial[ids] - torch.relu(
                    s["log_gain"][ids] - initial_gain[ids]
                )
        torch.save(weights, HERE / (out + ".pt"))
        (HERE / (out + ".terminal.json")).write_text(json.dumps(hist, allow_nan=False))


if __name__ == "__main__":
    mild = sys.argv[1] in ("--mild", "--boost")
    boosted = sys.argv[1] == "--boost"
    job = Terminal(mild, 1.8 if boosted else 1.35)
    for name in sys.argv[2 if mild else 1 :]:
        job.run(
            name, "dev3/" + ("more" if boosted else "soft" if mild else "mb") + name.split("/")[-1]
        )
