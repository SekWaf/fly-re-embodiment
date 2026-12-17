# Smell cells per antenna: wiring audit (2026-12-10) - observation, not a test

Owner asked (2026-12-10 15:28, "Yes, check smell input"): why do the right antenna's smell cells fire ~49% more than the
left's in the walking food test (docs/tracks/speed-anchor-walk-PLAN.md Result)?

Audit: scripts/smell_sides_audit.py -> runs/smell-sides/audit.json; picture docs/results/2026-12-10-smell-cells-per-antenna.png
(scripts/smell_sides_png.py). Independent check: runs/orchestra/r6/answer-AJ-smellsides.md (Astra 6.2 high, read-only).

## Findings (checked by the reviewer)
- Male map (MaleCNS v1.0): 883 left, 1,343 right, 409 side-unknown smell receptor cells (antennal nerve only: 798 / 1,247 / 406).
  The model drives and rests only sided cells, so the 409 get no input.
- Not a code bug: at equal 8 Hz rest the model requests 52.1% more right spikes; per cell the right fires 1.8-2.3% less.
  Cell count explains the 49% total excess.
- Connections into the brain: right/left 1.63 overall, 1.41 weighted by vinegar response (antennal nerve only: 1.69 / 1.48).
- Female map (FlyWire v783): 1,116 left / 1,132 right; right/left 1.01 overall, 0.99 vinegar-weighted.
- Real flies: one fully traced type (DM6) had 27 left / 26 right axons (Tobin et al. 2017). Typical whole-antenna
  left/right variation across males: UNVERIFIED.

## Corrected claim
The 409 unsided cells cannot be assigned to one antenna: their output leans right (30/70, like right cells), but most
smell cells project to both brain halves and curator notes point both ways (186 hemiORN_R, 79 hemiORN_L). So "left
antenna under-traced" means: fewer left cells are identified and connected in this map, not proven missing in the fly.

## What it cannot show
Whether this imbalance causes the failed steering. The 2026-12-07 held-still replay (brain did not follow the
stronger side) ran with this imbalance in place, so that negative result may be partly due to it.
