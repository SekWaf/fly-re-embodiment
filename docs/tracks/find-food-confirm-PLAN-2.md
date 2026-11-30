# Fresh-seed food test, always-hungry version (written before running, 2026-11-29 19:08)

Why: the owner asked (2026-11-29) whether the fly fails to find food because it is not hungry,
and to check whether it still fails when kept hungry. Until now no whole food test modelled
hunger: the brain had the fed fly's smell sensitivity.

What hunger changes in the model (src/fly_reembodiment/hunger.py, measured, opt-in): starvation
raises the release of the smell receptor neurons of DM1 x1.76, DM2 x1.6, DM4 x2.2 and lowers DM5
x0.38 (Root et al. 2011 Cell; Ko et al. 2015 eLife; read from figures). DM1, DM2 and DM4 are three
of the six vinegar channels this food test drives. hunger_hours 24 = the plateau; it stays on for
the whole trial, also after meals ("always hungry"). Not modelled, so unchanged: hungry flies'
higher sugar-taste sensitivity, their readiness to stop on food (Corrales-Carvajal 2016: deprived
flies stop more), walking speed. An earlier wind-tunnel test (docs/tracks/hunger-PLAN.md) found
hunger raised the smell signal by about a fifth but no measurable behaviour change in 8 trials.

Arm full9 = full8 (the candidate of PLAN.md) + hunger_hours 24. Nothing else changed. Same
fresh seeds 1300-1307, folder runs/find-food-confirm; paired with full8 and the default control
of PLAN.md.

Judged once (find_food_test.py --study confirm summary, field met9; incomplete unless all its 8
runs and the default's are complete with the planned settings): MET if full9 eats in >= 4 of 8
and in more trials than default. Reported, not judged: trials with a foot on sugar, mouth on
sugar, eating, foods found, closest approach, time in odor, compared with full8 seed by seed.
