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

## Result (read 2026-11-29 21:01): both diagnostics point to a cause

All 16 runs complete (scorer: complete). Compared with full8 on the same seeds (ate 2, foot 4,
mouth 2, foods 2):

| arm | foot on sugar | mouth on sugar | ate | foods found | first meals (s) |
|---|---|---|---|---|---|
| full8 (runs/find-food-confirm) | 4 of 8 | 2 | 2 | 2 | 4.1, 4.3 |
| diag_big (real-size patches, radius 1.5 mm) | 6 of 8 | 5 | 5 | 6 | 3.6-4.5 |
| diag_odorcap (strong odor scaled to mid-range) | 5 of 8 | 4 | 4 | 4 | 3.7, 3.8, 4.6, 19.1 |

By the rule above both point to a cause (each ate in at least 2 more trials than full8 and in 4
or more of 8). With the real assay's patch size the paths are almost the same as full8's (closest
approach and time in odor nearly unchanged), but more of the near passes become foot contact and
then meals. With strong odor scaled down (left/right ratio kept), the paths change: the fly gets
closer in some trials (1303: 3.4 -> 1.4 mm) and eats there. Reading: (1) our hand-set patches are
smaller than the real assay's, and much of the "failure" is that; (2) the saturating smell input
also costs meals, so real gain control/adaptation is worth building. 8 trials each; not a model
change and not a confirmation.

## Correction (2026-11-29 22:45, after the reading above)
The reading of diag_odorcap above is not supported. Runs are deterministic; the odor cap acted
only 1-7% of the time, but every path split 0.04-0.08 s after the cap first acted, so each
diag_odorcap trial is effectively a new trial (the always-hungry version also reshuffled which
seeds ate). 4 of 8 against 2 of 8 cannot be told apart from that reshuffle. Replaying the
recorded odor (scripts/smell_contrast_replay.py) shows no lost left/right difference near the
food: within 2 mm the current input differs by about 5 Hz between the antennae and the higher
side is the food side in 100% of samples. diag_big stands: its paths are identical to full8's
until the head first comes within about 3 mm of a patch. Follow-up: runs/find-food-confirm2/PLAN.md.
