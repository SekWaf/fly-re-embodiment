# Result reviewer (Astra 6.2 high, read-only): independent review of the leg-sense replay result before the owner sees it
Read AGENTS.md ("Unbiased tests"), docs/tracks/leg-senses-PLAN.md (plan, review fixes, pre-run notes), the scorer
output runs/leg-senses/score.json (+ score.log, queue.log, w1.log, w2.log), scripts/leg_senses_score.py,
scripts/leg_senses_run.py, src/fly_reembodiment/leg_senses.py. You did not design or run it.
1. Re-score: run nothing heavy; re-read the per-trial rows in runs/leg-senses/w1 and w2 (find the saved files) with your
   own short python (read-only: print, do not write) and confirm P1 numbers (straight - off DNa02 mean, SD, 12/12),
   straight - stand, the arm means, and the input-check failures (left_only/right_only claw "recruited" = false).
2. Verdicts as the frozen rules give them. P3 is "not readable" because the claw gate failed: is that the correct
   application of the plan's rule? (Claw is a position sensor; stand holds a tonic angle.) Do not change the verdict;
   say what wording is honest, and what the sides-swap numbers may be said descriptively.
3. Check my draft reading (correct or refute each):
   a) Leg replay alone raises DNa02 from ~0.06 Hz (off) to ~29 Hz (straight), near/above the real walking median 20 Hz
      (range 6-26 in five recordings).
   b) Almost all of it comes from the front-leg touch input (touch only ~30 Hz; hook/claw/club only ~2 Hz). That input
      is the least certain one: bristle location UNVERIFIED, 280 Hz peak BORROWED from one femur bristle.
   c) Left-only replay turns the brain left (DNa02 L ~33 / R ~0.7 Hz, yaw +124 deg/s), right-only turns it right
      (L ~0.4 / R ~23, yaw -86), 12/12 each - descriptive only. The left side is stronger, and with exactly mirrored
      input the afferent spike totals already differ (touch 19213 vs 15132, hook 1889 vs 2652 over stand), so the map
      has unequal sensor cell numbers per side.
   d) Straight (bilateral) replay leans left (L-R +7.4 Hz, yaw +27 deg/s, 12/12).
4. What it cannot show; anything overclaimed; the single most useful next test.
FINAL message: corrections list, then a short honest summary paragraph for a non-programmer (<= 120 words). <= 700 words.
