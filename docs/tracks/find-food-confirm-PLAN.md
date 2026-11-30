# Whole food test on fresh seeds: the brain fly that reaches food like a real fly (written before running, 2026-11-29 18:02)

Why: owner direction 2026-11-29 (debug on the old seeds, confirm on fresh seeds; record the seeds
and pass rule before running). On the old seeds 990-997 the best arm ate in 2 of 8 (full4) and
the foot-on-sugar stop alone in 0 of 8 (full5), because the fly stopped with its mouth short of the
sugar. Real flies stop in the same places (head a median 0.46 mm outside the edge, runs/real-arrival)
and feed from up to 1 mm outside (Corrales-Carvajal et al. 2016). Short test 3
(runs/foot-to-mouth/PLAN-3.md): with that measured reach the fly ate after every front-foot contact.

Scene, brain and 30 s as all earlier whole food tests (scripts/find_food_test.py; configs/food_brain.toml
foods: three sugar patches, radius 0.8 mm, odor plume carried by the wind).
Study "confirm": FRESH seeds 1300-1307 (never run before), folder runs/find-food-confirm. In this
study every arm also records which feet stand on the food (record_feet_on_food; changes nothing).
Arms, all on the same 8 seeds:
- default: the loop as it is (control);
- full4: measured steering, compass model, pivot search, real walking speed (best so far);
- full5: full4 + the foot-on-sugar stop (x0.15, owner-approved stand-in);
- full8 (candidate): full5 + the movable proboscis + a foot on sugar extends it (stand-in) +
  the measured feeding reach (mouth counts on the food when extended with the head centre within
  1 mm of the patch edge; owner 2026-11-29 "do A"). The brain still decides whether to eat.

Judged once (find_food_test.py --study confirm summary, field met8), only if all 32 runs are
complete with the planned settings (else "incomplete"): MET if full8 eats in >= 4 of 8 trials and
in more trials than default.
Reported for every arm, not judged: trials in which a foot reached sugar, trials in which the mouth
was on sugar, trials that ate, foods found, first meal time.

## Result (judged 2026-11-29 19:56): NOT MET, full8 ate in 2 of 8 (needed 4)

All 32 runs complete with the planned settings (scorer: complete). met8 = false.

| arm | foot reached sugar | mouth on sugar | ate | foods found |
|---|---|---|---|---|
| default | 0 of 8 | 0 | 0 | 0 |
| full4 (best on the old seeds, 2 of 8 there) | 2 of 8 | 0 | 0 | 0 |
| full5 (+ foot-on-sugar stop) | 2 of 8 | 0 | 0 | 0 |
| full8 (+ mouth extension and measured feeding reach) | 4 of 8 | 2 | 2 (seeds 1304, 1305; first meals 4.1 and 4.3 s) | 2 |

On fresh seeds the candidate is the only arm that ate (2 vs 0), but it misses the bar. In half the
trials no foot ever reached sugar; the fly was in odor only 5-12% of the time. In the 4 trials
where a foot reached sugar, the mouth got within reach in 2.
