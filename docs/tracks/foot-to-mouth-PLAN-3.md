# Short test 3: the measured feeding reach (written before running, 2026-11-29 17:52)

Why: real flies' heads stop a median 0.46 mm outside a sugar patch's edge (runs/real-arrival,
Corrales-Carvajal et al. 2016 tracks: 11,482 stops), the same range as our fly's (short tests 1-2:
head 0.0-1.4 mm outside), and real flies feed from there: 95% of first proboscis extensions with
the head centre within 1 mm of the edge. Ours needs the mouth tip over the sugar. Owner
2026-11-29: "Yes, do A": count the mouth as on the sugar when the head centre is within 1 mm of
the edge and the proboscis is extended; the brain still decides whether to eat.

Arm stop015_mouth_leg_reach (scripts/foot_to_mouth_test.py): food test 6's brain fly with the
x0.15 foot-on-sugar stop, the movable proboscis, the foot-triggered extension stand-in (a foot on
sugar extends it), and feeding_reach {head_mm 1.0, min_extension 0.5} (head centre = middle of
the head capsule mesh, what an overhead camera tracks). Sugar 3.5 mm ahead and 0, 0.6, 1.0 or
2.0 mm to the left; seed 1200; 4 s. Paired with the earlier stop015_mouth_leg trials (same
setup without the reach rule; none ate at 0.6, 1.0, 2.0).

Exploratory: if it eats at 0.6 and 1.0 mm (front-foot contacts, head within 1 mm of the edge),
the candidate goes to the fresh-seed whole food test (to be pre-registered separately). Recorded
as before, plus the head-centre distance.

## Result (2026-11-29 17:59, exploratory)

| sugar to the left | first foot | mouth on sugar (by the reach rule) | ate | without the rule (short test 2) |
|---|---|---|---|---|
| 0 | left front, 0.48 s | 0.50 s, for 0.64 s | 0.74 s | ate (stop015 arm, short test 1) |
| 0.6 mm | left front, 0.50 s | 0.52 s, for 0.48 s | 0.60 s | no (mouth 0.01 mm short) |
| 1.0 mm | left front, 0.38 s | 0.40 s, for 0.74 s | 0.74 s | no (0.69 mm short) |
| 2.0 mm | left middle, 0.86 s | never (head centre stayed 0.97 mm or more outside, mostly further) | no | no |

With the measured reach, the fly eats after every front-foot contact here, 0.1-0.35 s after its
mouth counts as on the sugar (6-11 feeding motor-neuron spikes before the meal), and the stop
then lasts only until the meal (0.5-0.76 s). The middle-foot contact still fails: the head
stays about 1 mm or more outside the edge, at the limit of the real reach. Candidate for the
fresh-seed whole food test: food arm full8 (runs/find-food-confirm/PLAN.md).

## Correction (2026-11-30): the reach rule does not hold
The owner saw in a video that the mouth was not on the sugar during a meal. The 1 mm reach is how
the real study scored feeding from tracked head centroids, not how far a mouth reaches: in the
flybody model the fully extended labellum is about 0.2 mm in front of the head centre and 0.9 mm
below it (scripts/flybody_proboscis_reach.py). The rule let the labellum taste sugar 1 mm away.
It is no longer used (runs/find-food-confirm2/PLAN.md, correction 2).
