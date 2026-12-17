# Independent end-of-task review (Astra 6.2 high, read-only). You did not design or run this work.

Repo: C:\My Projects (AW)\fly-re-embodiment. Read AGENTS.md section "Unbiased tests" (nine rules).

Task under review: approach A (owner 2026-12-11), fit a connectome rate model's per-type numbers to recordings,
then a held-out held-still side test. Two rounds:
- docs/tracks/rate-fit-PLAN.md (v1, plan + Result + deviations), runs/rate-fit/fit.py, score.py,
  results/seed0-4.json, score.json, diag/attenuation.py/.json
- docs/tracks/rate-fit-v2-PLAN.md (v2, plan + Result), runs/rate-fit/fit2.py, score2.py, results_v2/seed10-14.json,
  score.json, seed*.log, queue2.log
- Model: src/fly_reembodiment/brain/ratemodel.py (options pre_gain, norm_in)
- Picture for the owner: docs/results/2026-12-11-fitted-brain-side-test.png (script scripts/rate_fit_png.py)
- Target data sources: runs/orchestra/r8/answer-T-targets.md, answer-U-downstream.md

Check, and report only concrete problems with file:line and the corrected statement:
1. Recompute the held-out verdicts and every number in both Result sections and the picture from the seed JSONs.
2. Does the held-out test code match the plan (arms, A values, measure window, pass rule)? Is any held-out
   (Rayshubskiy 2025) number used as a fit target? Is the DNa02 resting target (Yang 2024) independent?
3. Are fit targets in fit2.py transcribed correctly from answer-U-downstream.md and answer-T-targets.md?
4. Rule compliance: plan before run, deviations labelled, n and spread reported, "cannot show" sections,
   the v2 "not blind" statement. Anything claimed as a cause that is only an observation?
5. Is the reading "the cells between lateral horn / mushroom body and DNa02 are unconstrained, so the signal
   does not cross them" supported, or overstated? Check diag files and v2 numbers.
6. Any code bug that would change a verdict (e.g. side labels, cell selection, the rollback keeping held-out-
   independent parameters, norm_in math).
Be concise: a numbered list of findings, most serious first, then a one-line overall verdict. Under 80 lines.
