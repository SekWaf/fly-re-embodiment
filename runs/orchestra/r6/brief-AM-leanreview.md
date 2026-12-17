# Helper AM (Astra 6.2 high, read-only): independent end-of-task check of the lean trace

You did not design or run this test. Repo: C:\My Projects (AW)\fly-re-embodiment. Do not edit files;
write your findings as your final answer.

Question tested: with the left antenna's missing smell cells mirrored in (D-FLY-11), right-antenna
smell still drives the vinegar relay cells ~2.7x more than left. Is the lean in the receptor cells'
own output wiring or further down?

Read:
- docs/tracks/lean-trace-PLAN.md (plan written and committed in d065aed BEFORE results; Result appended in 9ba13f3)
- AGENTS.md section "Unbiased tests" (nine rules)
- src/fly_reembodiment/brain/malecns.py: functions mirror_all_orns and the mirror_all_orns branch in model(); compare with mirror_left_orns
- src/fly_reembodiment/foraging.py (config key malecns_mirror_all_orns)
- runs/lean-trace/hold.py (harness, copied from runs/mirror-left-orns/stage1.py), runs/lean-trace/score.py, runs/lean-trace/score.json
- raw trials: runs/lean-trace/results/hold/*.json ; reference: runs/mirror-left-orns/results/hold/on-*.json
- tests/test_malecns_mirror_all_orns.py
- picture: docs/results/2026-12-10-lean-trace-held-still.png and scripts/lean_trace_png.py

Check, and report each as OK or a concrete defect:
1. Recompute every number in the Result table and the paired drops from the raw JSON independently (do not reuse score.py). Confirm the frozen verdict follows the frozen rules.
2. Does the diagnostic build do what the plan says (every receptor cell of the onto side silenced and given no stimulus; one mirrored copy per source-side receptor cell; edges mirrored with the same rule as mirror_left_orns)? Any defect that could change the result (e.g. silenced cells still feeding the brain, copies missing inputs/outputs, double-counting, side labels wrong so the stimulus or the spike counts hit the wrong cells)?
3. Is the "on" arm truly identical to the earlier Stage 1 on arm?
4. Are the Result's "Observation, not a test" sentences and the picture's title/footer supported by the data, and labelled at the right strength under the nine rules? Flag any overclaim (e.g. the title says "mostly the left antenna's weaker wiring" while the frozen verdict is MIXED; swapR differs in cell count as well as per-cell wiring).
5. Anything the report must add under "what it cannot show".

Answer in plain text, under 60 lines, defects first.
