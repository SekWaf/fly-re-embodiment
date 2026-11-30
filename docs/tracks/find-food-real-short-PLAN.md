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
