# Measured DNa02 firing: real fly vs model (observation, not a test)

2026-12-07 23:10 PT. Source: Rayshubskiy et al., eLife 102230 (Harvard Dataverse doi:10.7910/DVN/0NCLP1), single-cell
whole-cell DNa02 recordings in tethered walking flies. Downloaded 5 files (61-83 MB each, owner rule: under 100 MB) to
~/.cache/fly-reembodiment/data/rayshubskiy-2025/ (SHA256SUMS there): ephys_data_a2_s_03, _04, _05, _06, _07.
Script: scripts/dna02_rest_rate.py (python -I; output runs/dna02-rest/rates.json). Spikes: 50-1500 Hz band-pass,
threshold max(2 mV, 6 x noise sigma), 3 ms dead time (checked by eye on one 4 s trace, runs/dna02-rest/raw_snip.png).
1 s bins; bins within 3 s of an optogenetic stimulus dropped. Quiet = ball still the whole second (|fwd| < 1 mm/s,
|yaw| < 20 deg/s); walking = mean forward > 3 mm/s.

| cell (file id) | quiet s | quiet Hz | walking s | walking Hz | corr(rate, yaw) walking |
|---|---|---|---|---|---|
| 11634643 | 174 | 1.29 | 77 | 26.25 | -0.34 |
| 11634644 | 124 | 1.77 | 452 | 19.91 | -0.37 |
| 11634645 | 11 | 0.55 | 464 | 10.57 | -0.46 |
| 11634646 | 134 | 0.28 | 233 | 20.22 | -0.74 |
| 11634647 | 553 | 12.81 | 811 | 6.14 | -0.36 |

Reading: standing still, real DNa02 is near silent in 4 of 5 cells (0.3-1.8 Hz; one cell 12.8 Hz); walking, it fires
6-26 Hz (median 19.9) and its rate follows turning (all five correlate with yaw, same sign). Recorded side not in
these files, so the sign is not interpreted.

Model (male map): held still with no smell, DNa02 ~0.1 Hz (matches the quiet real fly). Walking in the arena
(steer-pilot active runs, 16 trials, 8 s), the steering cells fire ~2.3 / 2.7 Hz per side, about 5-10x below the real
walking rate.

Implication (a hypothesis, not tested): the real fly's turn cells sit in a high-firing, steerable range while it
walks; in the model they stay near the floor during walking, so small left/right smell differences cannot modulate
them. Whatever raises DNa02 during real walking (ascending walking signals from the nerve cord, neuromodulators; not
identified here) is missing from the model.

Cannot show: the cause of the walking-state rise; whether the sensitivity to small smell contrasts would follow;
transfer from these female tethered flies to our starved male model.
