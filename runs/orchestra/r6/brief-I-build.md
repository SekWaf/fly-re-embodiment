# Builder (Sol 6.2 high, workspace-write): leg-sense encoder + held-still replay runner + frozen scorer
Read runs/orchestra/r6/common.md, docs/tracks/leg-senses-PLAN.md (THE spec; follow it exactly), answer-E-legcurves.md
(numbers, curve sources), answer-F-body.md (code locations), answer-G-capture.md (trace npz fields, runs/leg-trace/).
Exception to common.md for this brief: you MAY add NEW files under src/ (src/fly_reembodiment/leg_senses.py) but must
not change any existing default; the option `leg_mechanosensation` stays False and nothing in the closed loop uses it
yet. No commits.
Build:
1. src/fly_reembodiment/leg_senses.py: cell binding from MaleCNS annotations (rootSide + entryNerve -> leg; types per
   class exactly as in the PLAN), and a pure encoder: (FeTi angle deg, FeTi rate deg/s, front tarsus contact bool)
   per leg per 20 ms window -> {cell_id: Hz}. Claw curve: digitize Mamiya 2018 Fig. 5D normalized curves as a small
   table in the file with a comment citing the figure and saying which points were read; if you cannot read the
   figure, write the table from the numbers in answer-E-legcurves.md and mark it "approximate, UNVERIFIED digitization".
   Each constant labelled MEASURED/BORROWED with source in a comment. Unit tests: tests/test_leg_senses.py (binding
   counts per class per leg per side; hook direction; touch train; off -> empty).
2. scripts/leg_senses_run.py: held-still runner following the existing pattern (scripts/walkmode_smellgate_run.py,
   walkmode_run.py, still_fly_smell_sides.py): male map defaults, odour 0, wind off, NO DNa02 drive (walking mode
   off), 3 s trials, seeds 169-174 (worker 1) / 175-180 (worker 2), 7 arms as in the PLAN (traces: stand.npz,
   straight.npz, left.npz -> left_turn, right.npz -> right_turn; for 3 s arms replay the trace's first 3 s; stand is
   2 s long: loop it), per-window rates merged by max into the brain input. Save per trial: DNa02/AN04B003/AN03A008
   spikes per side, afferent spikes per class per side, yaw, all spike counts (npz), plus one repeat per worker.
   --smoke flag runs 0.2 s of one seed for engineering only.
3. scripts/leg_senses_score.py: frozen scorer implementing exactly the PLAN's Measures, Input checks and Predictions;
   dry-run it on synthetic data (--dry-run) and show it produces each verdict branch.
4. runs/leg-senses/queue.sh (2 workers, 2 min stagger, then scorer), like runs/walkmode-smellgate/queue.sh.
Run the unit tests and ONE 0.2 s smoke (free RAM >= 18 GB first). Do not start queue.sh.
Deliver runs/orchestra/r6/answer-I-build.md (<= 600 words): files, test output, smoke output (afferent spikes per
side per class in the smoke), any place you deviated from the PLAN and why.
