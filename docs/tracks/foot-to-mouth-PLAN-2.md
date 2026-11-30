# Short test 2: foot on the sugar -> mouth aimed at it -> eating (written before running, 2026-11-29 17:05)

Why: short test 1 (PLAN.md): the eat decision works; with the sugar 1-2 mm to the side the mouth
stays 0.5-1.0 mm outside the sugar, and our mouth could only drop straight down. Owner
2026-11-29: build the mouth aim. Correction since then: real flies on sugar most likely stand
nearly still (PLAN.md Correction), so this test uses the x0.15 stop again.

New (stand-in, docs in src/fly_reembodiment/proboscis.py LegMouthAim): when a foot stands on
sugar, the head turns (up to 0.2 rad) and the mouth swings (up to 0.087 rad) toward the spot
that foot touched, held 0.5 s after the last foot leaves (McKellar et al. 2020: the proboscis
aims at the leg-contact site and the head moves toward the sugar, measured in the vertical plane
only; sideways aim UNVERIFIED; ranges from the flybody model). Measured before this plan
(body kinematics, scratchpad aim_geom.py): within these ranges the mouth tip moves at most about
0.15-0.18 mm sideways and 0.11 mm forward while still able to touch the ground, so it can close
gaps up to about 0.2 mm, not the 0.5-1.0 mm of short test 1.

Arms (scripts/foot_to_mouth_test.py): stop015_mouth_leg (x0.15 stop, movable proboscis, foot
extends it) and stop015_mouth_leg_aim (plus the head and mouth aim). Sugar 3.5 mm ahead and
0.6, 1.0 or 2.0 mm to the left (0.6 is new: a smaller gap), seed 1200, 4 s.

Exploratory, no pass rule. Expected from the kinematics: the aim helps only where the mouth
stops within about 0.2 mm of the sugar edge. Recorded as in PLAN.md plus aim time and head turn.
