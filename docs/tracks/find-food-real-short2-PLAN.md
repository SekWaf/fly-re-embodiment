# Short test 2: the mouth must touch the sugar, with a proboscis as long as the anatomy (2026-11-30 12:45, exploratory)

Why: after short test 1 (runs/find-food-real-short/PLAN.md) a close-up of the meal in seed 1403
showed the mouth over the sugar but about 0.3 mm in the air: the touch rule accepted a labellum
tip up to 0.7 mm above the floor (hand-set, no source), and our proboscis cannot reach the floor
at all: fully extended, its tip ends 0.74 mm below the head centre while a standing fly's head
centre is 1.08 mm up. Cause found: a hinge shift added earlier to hide a visible gap at the
rostrum-haustellum joint shortened the rostrum lever from 0.372 mm (the stock FlyGym anatomy;
flybody 0.377 mm) to 0.247 mm. With the stock hinge the extended tip ends 0.89 mm below the head
centre (flybody 0.92 mm; a feeding fly photographed side-on in McKellar et al. 2020 Fig 2A holds
its head roughly 0.85-0.9 mm above the food with the proboscis reaching straight down, scale
estimated from body proportions, UNVERIFIED). The joint opening is covered by a drawn-only sphere
(no mass, no collisions).

Arms (study "real-short2", the same 8 used seeds 1400-1407, sugar radius 1.5 mm, 30 s):
- real14: real11 (meals need the labellum on the sugar) + anatomical hinge + touch height 0.06 mm
  (the labellum tip point within 0.06 mm of the floor; at full extension the lowest labellum
  vertex is 0.047 mm below that point, so the labellum touches).
- real13: real14 + stops on sugar of real length (the open decision card's default A).

Not judged. Reported: meals; at each meal the labellum tip's distance from the sugar centre and
height above the floor; whether the extended proboscis reaches the floor while the fly stands.
Expectation: few meals (the mouth now has to reach the floor; a standing fly's fully extended tip
is 0.14 mm above it, a walking-posture fly's about at it), more with real13 than real14.

## Result (2026-11-30 13:45, exploratory, not judged)
No meals in either arm (real13 8 of 8 runs, real14 7 of 8: 1407 ran out of memory with four
brains at once; it never touched the sugar in short test 1 either).
- With a foot on the sugar and the proboscis fully extended by the foot (leg_proboscis_drive on;
  the "proboscis_extension" column is the brain's own motor-neuron signal, which stayed 0), the
  labellum tip hovered over the sugar edge 0.09-0.12 mm above the floor (touch needs 0.06):
  real14 1404 stood 27 s like that, 0.03-0.06 mm short of touching. The braked fly's head centre
  is about 1.0 mm above the floor; real feeding flies hold it about 0.85-0.9 mm (McKellar 2020
  Fig 2A, rough, UNVERIFIED) and are described as lowering their body before extending the
  proboscis (Thoma, Kobayashi, Tanimoto 2017 review, no numbers).
- real13 (real-length stops): after the stop ended the fly walked on; in 4 trials the mouth
  crossed the sugar low enough to touch (0.025-0.037 mm) for 0.6-2.3 s while walking, too briefly
  for the brain to decide to eat.
So with a real-length proboscis, the last missing step is the body lowering when the fly feeds.
