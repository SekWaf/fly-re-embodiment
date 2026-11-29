# Wind tunnel: compass model plus the lost-smell search stand-in (written before running, 2026-11-29 00:30)

Owner decision 2026-11-28: the search after losing the smell may use the published walking
model's rule (Alvarez-Salvado et al. 2018) as a labelled stand-in. Implementation
(cx_model.search_standin): the published model's OFF pathway with the authors' fitted filters
(plume.WindNavigator, its baseline turns, ON terms and up/downwind terms switched off), fed by
the compass model's odor gate; each search turn it draws becomes a 0.3 s goal to that side
(hand-set hold), carried through PFL3 to the brain's DNa02 like any goal; its slowing after odor
loss scales the forward drive (the loop's 0.43).

Scene, measures and seeds as runs/tunnel-cx (960-967), brain fly with the compass model and the
measured steering mapping, plus the stand-in (walker braincxs, scripts/tunnel_test.py --study
cxsearch). Reference: runs/tunnel-cx braincx, same seeds, without the stand-in.

Judged once: MET if, pooled over 8 trials, turn probability after > during, ground speed after
< during, upwind velocity during > before, and upwind velocity rises in >= 6 of 8 trials.
Reported: faster in odor, the full yardstick, the reference arm, search turn counts.

## Result (judged once, 2026-11-29 03:30)
NOT MET. Pooled over 8 trials (before / 2-3 s into odor / 1-3 s after odor):
- upwind velocity 0.58 / 1.15 / 1.37 mm/s, up in 6 of 8 trials: met;
- ground speed 4.65 / 4.92 / 3.32 mm/s: slower after, met (faster in odor too);
- turn probability 0.350 / 0.364 / 0.313: fewer turns after, NOT met.
Reference without the stand-in (runs/tunnel-cx braincx, same seeds): after = 4.75 mm/s, upwind
2.60, turn probability 0.332.
Exploratory, after judging: the stand-in did draw its search turns (45-69 turns in the 5 s after
odor loss per trial, mean size 17-28 deg, about 10 per second as in the published model), but
each became only a 20-degree goal for 0.3 s; the PFL3 left-right difference after odor loss was
0.7-2.6 Hz (1-9 Hz during odor), so DNa02 barely changed and the body's turning speed after odor
loss (30-35 deg/s) was lower than during odor (50-62 deg/s). Quick alternating small goals
cancel, as the first turn rule did for the published model. The slowing works; the turns do not
reach the body.
