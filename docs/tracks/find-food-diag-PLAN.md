# Two diagnostics for the whole food test (written before running, 2026-11-29 20:15)

Why: on fresh seeds the candidate (full8) ate in 2 of 8, and the always-hungry version also 2 of 8
(runs/find-food-confirm). The fly is in odor only 3-21% of the time and in half the trials no foot
reaches sugar. Two suspects (brief to the lead, 2026-11-29): (1) our sugar patches (radius 0.8 mm,
hand-set) are much smaller than in the real assay we measured (1.5 mm, Corrales-Carvajal 2016);
(2) near the source the smell input saturates (no adaptation or gain control in the model), so the
left/right difference is lost. Owner 2026-11-29: "Run them now". DIAGNOSTICS ONLY: neither
setting is adopted as part of the model by this test.

Arms (scripts/find_food_test.py --study diag; each = full8 + one change; seeds 1300-1307, paired
with full8 in runs/find-food-confirm):
- diag_big: food_radius_mm 1.5 (the real assay's patch size). Odor source, positions unchanged.
- diag_odorcap: odor_level_cap 0.2: whenever the mean odor at the two antennae exceeds 0.2 (the
  smell encoder's half-maximum point), both are scaled down so the mean is 0.2, keeping their
  ratio; weaker odor is unchanged. Stands in for what gain control would do, to see whether
  saturation is what loses the fly near the source.

Read once (summary --study diag), compared with full8 on the same seeds (2 of 8 ate, 4 of 8 a foot
on sugar, 2 of 8 mouth on sugar): trials that ate, foot on sugar, mouth on sugar, time in odor,
closest approach. A diagnostic "points to" a cause if it eats in at least 2 more trials than full8
(4 or more of 8) or reaches sugar with a foot in at least 2 more trials. No MET/NOT MET for the
model; the result decides what to build next.
