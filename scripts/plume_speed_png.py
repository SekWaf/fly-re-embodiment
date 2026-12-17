"""Picture: the food smell plume at the old hand-set wind (40 mm/s) and the measured one (150 mm/s).

Top-down snapshot of smell concentration around a source, plus time-averaged smell along the
centre line and 2 mm to the side. No fly, no brain. Same seed and settings except wind speed.
"""
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from fly_reembodiment.plume import PuffPlume

DT = 0.02
xs = np.linspace(-20, 2, 221)
ys = np.linspace(-6, 6, 121)
fig, axes = plt.subplots(2, 2, figsize=(13, 7.2), gridspec_kw={"height_ratios": [1.15, 1]})
for col, wind in enumerate((40.0, 150.0)):
    plume = PuffPlume((0.0, 0.0), math.pi, seed=3, wind_mm_s=wind)  # wind blows toward -x
    plume.warm_up(3.0, DT)
    snap = np.array([[plume.concentration((x, y, 0.0)) for x in xs] for y in ys])
    ax = axes[0, col]
    im = ax.imshow(snap, origin="lower", extent=(xs[0], xs[-1], ys[0], ys[-1]), cmap="magma",
                   vmin=0, vmax=0.3, aspect="equal")
    ax.plot(0, 0, "o", ms=10, color="#f2c14e", mec="black")
    ax.set_title(f"{'OLD hand-set' if wind == 40 else 'NEW measured'} wind {wind:.0f} mm/s: one moment",
                 fontsize=11)
    ax.set_xlabel("mm (wind blows to the left, away from the food)")
    ax.set_ylabel("mm")
    # time average over 20 s at points downwind
    downwind = np.array([1, 2, 4, 6, 8, 10, 12, 15])
    mean_c, mean_s = np.zeros(len(downwind)), np.zeros(len(downwind))
    for _ in range(round(20 / DT)):
        plume.step(DT)
        mean_c += [plume.concentration((-d, 0.0, 0.0)) for d in downwind]
        mean_s += [plume.concentration((-d, 2.0, 0.0)) for d in downwind]
    n = round(20 / DT)
    axes[1, 0].plot(downwind, mean_c / n, "-o", color="#2a78c2" if wind == 150 else "#9aa4ad",
                    label=f"{wind:.0f} mm/s, on the centre line")
    axes[1, 0].plot(downwind, mean_s / n, "--o", color="#2a78c2" if wind == 150 else "#9aa4ad",
                    label=f"{wind:.0f} mm/s, 2 mm to the side")
fig.colorbar(im, ax=axes[0, :], shrink=0.8, label="smell strength")
ax = axes[1, 0]
ax.set_xlabel("distance downwind of the food (mm)"); ax.set_ylabel("average smell (20 s)")
ax.legend(fontsize=9); ax.grid(color="#e3e3e3"); ax.set_title("Average smell the fly would meet", fontsize=11)
axes[1, 1].axis("off")
axes[1, 1].text(0, 0.9, "What changes with the faster, measured wind:\n"
                "- smell puffs travel ~4x faster from the food\n"
                "- the plume is narrower and patchier\n"
                "- other plume numbers (puff rate, spread, wander)\n  are still hand-set, as before\n\n"
                "Source: Demir et al. 2020 (walking flies in a\nsmoke-visualised plume), 150 mm/s main flow.",
                fontsize=11, va="top")
fig.suptitle("The arena's food smell, old vs new wind speed (no fly, same random seed)", fontsize=13)
fig.savefig("docs/results/2026-12-07-plume-wind-speed.png", dpi=120, bbox_inches="tight")
