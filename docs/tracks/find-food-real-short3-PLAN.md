# Short check 3: both owner decisions on (2026-11-30 16:20, exploratory)

Owner 2026-11-30 15:55 "Yes, both defaults": (1) a stop on sugar lasts a real stop's length
(median 2.84 s, log-normal sigma 0.95, at least 1 s; then the fly walks until every foot has left
the sugar); (2) a fly stopped on sugar lowers its body: every tibia flexed by 0.15 rad (ramp 0.15
s), head centre 1.08 -> 0.91 mm, so the fully extended anatomical proboscis reaches the floor.
Both labelled stand-ins.

Arm real15 (study "real-short3", the 8 used seeds 1400-1407, sugar radius 1.5 mm, 30 s): full10
smell input, meals need the labellum tip inside the sugar and within 0.06 mm of the floor,
anatomical proboscis, real-length stops, body lowering. Not judged; a check before fresh seeds.
Reported: meals, mouth position and height at each meal (scripts/meal_mouth_audit.py with the
0.06 mm height), close-up of a meal (scripts/mouth_closeup.py).

## Result (2026-11-30 17:05, exploratory, not judged)
7 of 8 runs complete (1406 failed; see its log). Ate in 2 of 7: 1403 at 6.62 s and 1404 at 3.82 s,
both with the labellum tip inside the sugar (1.16 and 1.26 mm from the centre) and touching the
floor during the meal (scripts/meal_mouth_audit.py, 0.06 mm). The body lowered fully in every
trial with a foot on the sugar (5). 1401 had the mouth touching over the sugar for 7 steps but
did not eat. 3 trials never touched the sugar (passed it). Not yet checked by eye in a close-up.
