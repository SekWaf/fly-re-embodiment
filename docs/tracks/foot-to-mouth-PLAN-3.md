# Short test 3: the measured feeding reach (written before running, 2026-11-29 18:00)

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
