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
