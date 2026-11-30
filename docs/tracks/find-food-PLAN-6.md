# Whole food test, sixth and seventh full arms: the stop at real numbers, and the mouth reach (written before running, 2026-11-29 15:05)

Why: runs/find-food PLAN-5 (NOT MET, 0 of 8). The owner asked why the fly stopped without eating
and to fix it (2026-11-29). Cause: the foot-on-sugar stop scaled the walking drive to x0.15, a
hand-made number; at that drive this body neither walks nor turns (1.3 mm/s at drive 0.13 only
when straight, about 0-4 deg/s turning; runs/tunnel/turn_sweep_low.json), so the fly froze with
its mouth 0.15-1.4 mm outside the sugar for 20-26 s.

Real flies (looked up 2026-11-29):
- On sugar they walk at about 0.30 of their speed on water and still turn at about 0.7 of their
  turning speed (Thoma et al. 2016 Nat Commun 7:10678, Fig 6i-j, read by eye from the figure:
  3.0 vs 9.9 mm/s; 62 vs 87 deg/s; steady state 30-60 s, n = 11-12). They slow down; they do
  not freeze.
- Sugar on the legs makes the proboscis extend and aim at the spot the leg touched, and the head
  moves toward the sugar (McKellar et al. 2020 eLife 9:e54978, Methods s4-13/s4-14, Fig 2H-M;
  tethered flies; which legs and reach in mm not in the paper). The path from leg to mouth runs
  through the nerve cord (Tastekin et al. 2025 bioRxiv, preprint), absent from the brain data.
- After stepping on food: stop, lower the body, extend the proboscis (Thoma, Kobayashi, Tanimoto
  2017 eNeuro, review, Fig 1B-D).
(docs/tracks/leg-sugar-behaviour-lit.md)

Arm full6: full5 with the stop at the measured speed: walking drive x0.38, which in this body
gives 0.30 of the walking speed (drive 0.164 -> 1.8 of 6.0 mm/s, runs/tunnel/straight_sweep_low.json,
measured 2026-11-29 before this plan). The brain's turning request is not scaled (as before);
the search stand-in's pivot is scaled by the same x0.38. hold 0.5 s unchanged (hand-made).
Arm full7: full6 plus the movable proboscis (proboscis = true) and the existing stand-in "a foot
on sugar extends the proboscis" (proboscis_leg_extension level 1.0, hold 0.5 s; runs/feed-proboscis2
MET). The brain still decides whether to eat (eating_rule brain). This stand-in was asked about
on 2026-11-29 ("approve a foot-on-sugar mouth reach?"); the owner answered "fix it". It is a
separate arm so its effect can be seen apart from the stop numbers. Note: this body's proboscis
tip moves only about 0.13 mm forward and 0.28 mm down at full extension, and it cannot aim
sideways or move the head.
Same scene, SAME seeds 990-997; default arm (0 of 8) is the paired control.

Judged once each (find_food_test.py summary, fields met6, met7): MET if the arm eats in >= 4 of 8
trials and in more trials than the default arm (0 of 8).
Reported, not judged: foods found; first meal time; foot-on-sugar time; mouth-on-food steps;
on-sugar vs off-sugar ratio of the fly's ground speed and of its absolute turning speed
(real: 0.30 and about 0.7).

## Stopped before judging (2026-11-29 15:26)

Stopped on the owner's direction (2026-11-29: first a short foot-contact-to-feeding test, then
fresh seeds for confirmation). Not judged: full6 990-992 had finished (none ate; the
middle-foot trials 991 and 992 slowed for 2.1 s and 1.4 s and walked on instead of freezing),
full6 993-996 were cut off unfinished (moved to runs/find-food/stopped-2026-11-29), full7 never
started. The scorer now reports this arm as incomplete (met6 = met7 = "incomplete").

## Correction (2026-11-29 16:40)

The "real" on-sugar numbers used here (walking 0.30 and turning about 0.7 of off-sugar, read by eye
from Thoma et al. 2016 Fig 6i-j) are most likely tracking noise, not movement. The paper tracks
frame to frame with errors of 0.108 mm (centroid) and 2.2 deg (body axis) and does not state its
frame rate; at 20 frames/s those errors alone give about 3.1 mm/s and 62 deg/s, the on-sugar values
read (docs/tracks/sugar-stop-search-lit.md). Its Fig 6c-d shows most flies on sugar not moving
within 1 s. So real flies on sugar most likely stand nearly still; the x0.38 stop is NOT a measured
setting, and the hand-made x0.15 was closer. After stopping, real flies lower the body and extend
the proboscis toward the touched spot (Thoma 2017 review; McKellar et al. 2020), and optogenetic
sweet-neuron activation gives stopping, then a local search (Corfas et al. 2019 Curr Biol 29:1660;
no leg-only line tested).
