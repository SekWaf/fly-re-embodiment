"""Joint terminal selection. Replay the complete original training set every proposal."""

from runtime import HERE, torch

# isort: split
import json
import sys

import numpy as np
from terminal import Terminal, state

LIMITS = {
    "olsen": 2.5,
    "ray": 0.6,
    "gaudry": 0.12,
    "rest": 0.15,
    "lh": 0.85,
    "mbon": 0.6,
    "kc_rest": 1.8,
    "dna02_rest": 0.5,
    "sat": 2.0,
}


class Joint(Terminal):
    def calibrate(self, name, out):
        self.full = True
        initial = state(name)
        history = []
        best = np.inf
        for boost in [1.35, 1.0, 1.6]:
            s = {k: v.clone() for k, v in initial.items()}
            s["log_gain"][self.kc] += float(np.log(boost))
            for j in range(5):
                if (HERE / "STOP").exists():
                    raise SystemExit("Stopped")
                trace = self.collect(s)
                mb, change = self.update(s, trace)
                L = self.losses
                if abs(mb - L["mbon"]) > 0.001 * max(1.0, mb):
                    raise ValueError((mb, L))
                ratios = np.array([L[k] / val for k, val in LIMITS.items()])
                # Retain all errors. Never pick by held wind, taste or walking outcomes.
                score = float(
                    10 * np.maximum(0, ratios - 1).sum()
                    + max(ratios)
                    + 0.3 * ratios.sum()
                    + 0.03 * L["reg"]
                )
                history.append(
                    {"boost": boost, "round": j, "losses": L, "score": score, "mbon": change}
                )
                print(
                    out,
                    boost,
                    j,
                    "mb/kc/ray",
                    round(mb, 3),
                    round(L["kc_rest"], 3),
                    round(L["ray"], 3),
                    round(score, 3),
                    flush=True,
                )
                if j > 0 and score < best:
                    best = score
                    weights = {k: v.clone() for k, v in s.items()}
                    idx = len(history) - 1
                if j > 0 and (L["kc_rest"] > 1.8 or mb < 0.02):
                    break
                for key, (_, _, g, b, g2, b2, _) in change.items():
                    ids = self.ids[key]
                    step = 1.0 if j == 0 else 0.75
                    delta = float(np.log(g2 / g)) * step
                    s["log_gain"][ids] += delta
                    s["bias"][ids] = float(
                        g * np.exp(delta) * ((1 - step) * b / g + step * b2 / g2)
                    )
                    s["log_out"][ids] = initial["log_out"][ids] - torch.relu(
                        s["log_gain"][ids] - initial["log_gain"][ids]
                    )
            # stop at first well-calibrated branch, not necessarily the last
            L = history[idx]["losses"]
            if all(L[k] <= v for k, v in LIMITS.items()) and L["mbon"] < 0.5:
                break
        torch.save(weights, HERE / (out + ".pt"))
        (HERE / (out + ".joint.json")).write_text(
            json.dumps({"history": history, "chosen": idx}, allow_nan=False)
        )


if __name__ == "__main__":
    job = Joint()
    for name in sys.argv[2:]:
        job.calibrate(name, sys.argv[1] + name[-2:])
