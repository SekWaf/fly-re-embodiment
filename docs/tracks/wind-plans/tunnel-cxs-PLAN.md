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
