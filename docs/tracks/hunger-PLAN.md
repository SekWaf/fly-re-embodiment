# Hunger: does a starved brain fly respond more to weak odor? (written before running, 2026-11-29 00:40)

Real flies (docs/tracks/hunger-numbers.md, read from figures): starvation raises receptor
output in DM1/DM2/DM4 (Root et al. 2011 Fig 4C: x1.76/1.6/2.2 at the lowest dose) and lowers
DM5 (Ko et al. 2015: x0.38); starved flies reach weak vinegar 3-4x as often (Ko Fig 1B: 21% vs
6% at 0.5%; Root Fig 2B: 24% vs 6%). Model (hunger.py, opt-in hunger_hours): those measured
gains on every output synapse of each glomerulus's receptor neurons, after 12 h (plateau).

Scene: the wind tunnel as runs/tunnel-cx but a weak odor pulse (tunnel_level 0.05: receptor
input about 30 Hz instead of 125; hand-set to probe the low-dose range). Brain fly with the
compass model and the measured steering mapping. Arms (scripts/tunnel_test.py --study hunger),
seeds 970-977 each: brainfed (no hunger gains), brainhungry (hunger_hours 12).

Judged once: MET if the hungry arm's pooled rise in upwind velocity (during odor 2-3 s minus
before) is larger than the fed arm's, and upwind velocity rises in more hungry trials than fed.
Reported: speeds, turn probability, odor-gate and relay rates.

## Result (judged once, 2026-11-29 04:32)
NOT MET. Upwind velocity rise (2-3 s into odor minus before): hungry +1.65 mm/s, fed +2.00;
upwind rose in 7 of 8 hungry trials, 8 of 8 fed.
Pooled (before / during / after): fed upwind 1.10 / 3.10 / 2.98, speed 4.67 / 4.71 / 4.73;
hungry upwind 1.10 / 2.75 / 2.78, speed 4.67 / 4.60 / 4.63.
Exploratory, after judging (12-20 s, odor on): the compass model's odor neurons fired 22.1 Hz
hungry vs 18.2 Hz fed (gate 0.71 vs 0.63), so hunger raised the smell signal by about a fifth as
built; |PFL3 left-right| 1.7 vs 1.5 Hz. That change is too small to show in 8 trials.
Side finding: with this weak odor the fed brain fly's upwind rise (+2.0 mm/s, 8 of 8) is larger
than with full odor in runs/tunnel-cx (+0.57, 6 of 8), as expected if strong odor masks DNa02.
