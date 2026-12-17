# Where the left/right smell difference is lost (observation, not a test)

2026-12-07 23:30 PT. Script: scripts/lateral_signal_trace.py (saved counts only, no new runs). Output:
runs/female-lean/male_lateral.txt and male_lateral_*.csv. Male map (MaleCNS v1.0, current defaults).

Measure: for each cell type with members on both sides, "ipsilateral gain" = mean over matched pairs of
[left cells' change - right cells' change] / 2, where change = counts with the stronger smell on the left minus counts
with it on the right (same seed). Positive = the more-smelling side fires more. t = mean / (SD / sqrt n).

| data | pairs | smell receptors (t) | DM1 relay DM1_lPN | lateral horn LHCENT2 | DNa02 (turn cell) |
|---|---|---|---|---|---|
| arena replay, real arena smell (~0.5-2% L/R) | 32 | t 5.5-7.6, all receptor types | +1.0 (SD 4.2), t 1.4 | +0.1 (2.3), t 0.4 | +0.1 (2.0), t 0.4 |
| held still, one antenna only, 0.044 | 16 | t 70-270 | +87 (5.4), t 65 | +43 (3.2), t 54 | +0.6 (0.7), t 3.6 |
| held still, one antenna only, 0.17 | 16 | t 100-280 | +97 (5.5), t 70 | +47 (2.8), t 68 | +5.2 (2.1), t 9.8 |

Reading:
- With real arena smell, the receptors carry the side reliably, but already at the first relay (projection neurons)
  the difference is within seed-to-seed noise. The side is lost at the receptor -> relay step, before any of the
  downstream circuitry examined earlier.
- With one antenna only (a huge contrast), relay and lateral horn carry the side strongly, but the turn cell picks up
  only a small part (t 3.6 at the weak level).
- Why the relay loses a small contrast: every relay cell gets receptor input from both antennae. In the map the
  same-side contacts are already larger than opposite-side ones (male 317,597 vs 153,451 synapses, ratio 2.07; DM1
  10,558 vs 7,134; female map 1.50). So a measured "ipsilateral release advantage" (Gaudry et al. 2013, ~40%) seems
  largely present in the wiring already; adding it again (the old `ipsi_boost` option) would likely double count.
  With ratio ~1.5, a 2% receptor contrast becomes ~0.4% at the relay input (arithmetic: (1.5-1)/(1.5+1) x 2%).
- Consistent with the literature view that walking flies in turbulent plumes rely mainly on wind direction and odour
  timing rather than comparing the two antennae (Alvarez-Salvado et al. 2018; Demir et al. 2020; UNVERIFIED by me
  here beyond earlier project notes).

Cannot show: whether real flies detect 2% bilateral differences; cause (correlational reading of saved runs).

## Wind (2026-12-07 23:50 PT; runs/wind-trace, scripts/wind_trace_run.py + lateral_signal_trace.py wind)
Held still, wind 40 Hz per JO cell (top sweep gain), from the left vs from the right, 8 seeds, smell 0 and 0.044,
all-cell counts saved (observation, not a test). Same measure as above (left cells' change minus right cells').
- Wind side spreads far: 1,238 of 3,142 bilateral responding types differ beyond |t| 3 (smell arena replay: 55).
- It reaches the cells that feed the turn cells: DNae005 -7.6 (SD 4.1, t -5.3) without smell, -5.4 (1.8, t -8.5)
  with smell; DNa03 -7.1 (t -3.6) without smell. Negative = the cell on the side AWAY from the wind fires more.
- Turn cell DNa02: -0.9 (1.3) without smell, +1.1 (1.7) with smell; within noise (floor: few spikes).
Reading: wind direction is not lost on the way; it arrives at DNa02's inputs, but on the downwind side, and DNa02
itself is too quiet to follow. If DNa02 were in its measured walking range, this wiring would predict turning AWAY
from the wind (downwind) at least without smell. Real flies bias downwind without smell and upwind with it
(Alvarez-Salvado et al. 2018; UNVERIFIED here). This sets a prediction for the walking-mode test.

## Wind brake route, wiring only (2026-12-08 01:20 PT, before the gain-sweep result; observation, not a test)
scripts/jo_to_mdn_paths.py, runs/walkmode/jo_to_route.csv. Two-step signed weight (JO -> excitatory intermediate ->
target) per JO cell, male map with model weights. No JO group touches the route directly.
| target | C_left | C_right | E_left | E_right |
|---|---|---|---|---|
| DNpe023 L / R | 5.6 / 0.2 | 1.1 / 12.5 | 33.3 / 0.0 | 0.1 / 4.8 |
| GNG316 L / R | 11.4 / 1.3 | 1.2 / 15.0 | 30.3 / 2.6 | 0.2 / 28.7 |
| MDN L / R | 3.3 / 4.7 | 20.1 / 17.9 | 25.8 / 90.7 | 57.4 / 49.0 |
Reading: per cell, the left antenna's E cells reach DNpe023 ~7x and MDN ~1.6x more strongly than the right's, on top
of having more cells (157 vs 110). The count-matched arm of docs/tracks/walkmode-gain-PLAN.md scales rates only, so
this predicts the matched arm will NOT remove the asymmetry fully. Two-step sums ignore timing and thresholds.

Female map (FlyWire v783), same measure (scripts/jo_to_mdn_paths_female.py; raw signed synapse counts, so only ratios
compare across maps). JO cells C 56/40, E 173/164. Per E cell, two-step to MDN (both sides) relative to two-step to
DNa02 (both sides): left antenna 0.05, right 0.13 (male map, model weights: 0.23 and 0.30). DNpe023: 0.7 per left E
cell, 0.0 right (male 33 / 4.8). Reading: the wind -> backing-up route is relatively 2-5x weaker in the female map
and the DNpe023 link nearly absent; whether this is sex difference or tracing cannot be told here.
