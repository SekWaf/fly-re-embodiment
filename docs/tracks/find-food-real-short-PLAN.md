# Short test: meals need the mouth on the sugar; does a real-length stop let the fly reach it? (2026-11-30 09:55, exploratory)

Why: the owner saw that the mouth was not on the sugar when the fly "ate" (runs/find-food-confirm2/
PLAN.md, correction 2). The head-centre reach rule is withdrawn; a meal now needs the labellum tip
inside the sugar. Earlier work (docs/tracks/foot-to-mouth-PLAN-2.md) showed head and mouth aim move
the mouth only about 0.1 mm, so after a foot touches the sugar the body must move. Real flies that
stop with the head just out of reach stop for about 3 s, then step about 0.7 mm closer (56%) or
walk away (36%) (docs/tracks/real-stop-outside-reach.md). Our stop lasts as long as a foot is on.
This prepares the default of the owner's decision card "how long to stop on sugar" (A: real stop
length) as an opt-in option, to show evidence; it is not adopted until the owner answers.

Arms (study "real-short", seeds 1400-1407 = confirm2's first 8, already used: a short debugging
test, not a confirmation), sugar radius 1.5 mm, 30 s:
- real11: full10 without the reach rule (meals need the labellum tip on the sugar).
- real12: real11 + the stop on sugar ends after a length drawn from the real stops (median
  2.84 s, log-normal sigma 0.95, at least 1 s); then the fly walks normally until every foot
  has left the sugar, and the stop can start again.

Not judged (exploratory). Reported: trials that ate, with the labellum tip inside the sugar at
the meal (scripts/meal_mouth_audit.py), foot on sugar, time stood next to the sugar, closest
labellum approach. Expectation written now: real11 eats in 0-2 of 8 (the fly stands ~1 mm short),
real12 in 1-5 of 8. If real12 helps, a pre-registered test on new seeds follows, after the owner
answers the decision card.

## Result (2026-11-30 11:00, exploratory, not judged; all 16 runs complete)
Every counted meal now had the labellum tip inside the sugar (scripts/meal_mouth_audit.py).

| seed | foot on sugar first (s) | real11: stood (s), ate | real12: stopped (s), then | real12 ate |
|---|---|---|---|---|
| 1400 | 3.64 | 26.4, no (mouth 0.75 mm outside the edge) | 4.1, walked away | no |
| 1401 | 3.96 | 26.0, no (mouth 0.96 mm outside) | 6.3, walked away | no |
| 1403 | 3.08 | 6.2, yes at 8.92 s (mouth crept onto the edge) | 3.3, stepped closer | yes, 6.90 s (mouth 0.48 mm from centre) |
| 1404 | 2.94 | 27.1, no (mouth 0.02 mm outside) | 1.5, stepped closer | yes, 4.74 s (0.83 mm from centre) |
| 1402, 1405-1407 | never (passed the sugar 3.1-4.2 mm away) | - | - | - |

- real11 ate in 1 of 8, real12 in 2 of 8. With the stop lasting while a foot is on, 3 of the 4
  flies that touched the sugar stood for about 26 s, 0.02-0.96 mm short, and never ate. With
  real-length stops (1.5-6.3 s) 2 of those 4 then stepped closer and ate with the mouth on the
  sugar and 2 walked away (real flies in that position: 56% step closer, 36% walk away).
- The other half of the trials never touched the sugar: they passed 3-4 mm from it and walked on
  (the lost-smell problem; docs/tracks/odor-offset-lit.md).
- Small and on used seeds: this shows the mechanism, not a rate. The real-length stop is the
  default of the owner's open decision card; not adopted until answered.
