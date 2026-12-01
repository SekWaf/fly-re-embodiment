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

## Result (2026-11-30, exploratory)

All 8 trials completed the full 30 seconds. Seed 1406 ran out of memory in the original batch and completed on a retry with its original settings. The failure log and partial run are retained.

Six trials put a foot on the sugar. Four recorded labellum contact. The simulator logged two brain-triggered feeding intervals. One held contact at all 20 samples of the 0.4 s interval.

| Seed | Feeding onset (s) | Tip distance from centre at onset (mm) | Tip height at onset (mm) | Samples in contact |
| --- | ---: | ---: | ---: | ---: |
| 1403 | 6.62 | 1.155 | 0.084 | 1 of 20 |
| 1404 | 3.82 | 1.260 | 0.037 | 20 of 20 |

The provisional 2-of-7 tally accepted any contact during a logged feeding interval. In 1403 the tip met the rule at 6.60 s, lifted above the cutoff at onset, and briefly touched again at 6.64 s. Sustained-contact scoring excludes the interval. Seed 1404 touched continuously in the trace for 0.58 s, including the entire feeding interval. Its offscreen replay matched the original run across all 211 replayed samples for position, onset and mouth geometry. The close-up at onset shows the labellum on the patch. [Seed 1404 close-up](../../docs/results/2026-11-30-real15-seed1404-mouth-contact.png)

Seeds 1401 and 1406 had short touches without triggering a meal. This check supports a reproducible mouth-contact example. The fresh paired study uses sustained contact and an odor-blind control. [Fresh-seed protocol](../../docs/tracks/find-food-real-confirm-PLAN.md)
