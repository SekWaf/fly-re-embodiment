# Helper G (Sol 6.2 high, workspace-write): record leg traces from the simulated body for a held-still replay test
Read runs/orchestra/r6/common.md and runs/orchestra/r6/answer-F-body.md first (code locations).
Owner decision 2026-12-08 (D-FLY-7 A): add leg touch and position sensing. The held-still replay test needs recorded
leg data from the simulated body. Do NOT change src/.
Task: write scripts/capture_leg_trace.py that runs the BODY ONLY (FlyGym/MuJoCo, the project's existing six-leg gait
controller as used in src/fly_reembodiment/physics.py / foraging.py; NO brain), headless (no window, no viewer), and
saves runs/leg-trace/<name>.npz with, every physics step or every 1 ms (state which): time; for each of 6 legs
(lf,lm,lh,rf,rm,rh) the named joint angles and velocities of all leg DOFs (rad, rad/s; names saved); the geometric
femur-tibia included angle (rad, increases toward extension) and its rate; per-segment ground contact force XYZ for
tibia and tarsus1-5 and a boolean contact flag; body position/heading.
Record: (1) standing still 2 s (no stepping, legs on the ground); (2) straight walking 3 s at the project's normal
walking command; (3) turning left 3 s and (4) turning right 3 s with mirror-equal commands. Discard the first 0.5 s
settling and say so. Check and report: left/right mirror symmetry of (2) (per-leg mean FeTi angle and contact duty
cycle L vs R), and that (3) and (4) are mirror images (swap legs). Report file sizes and run time. Keep each run short;
free RAM must stay >= 8 GB.
Deliver runs/orchestra/r6/answer-G-capture.md (<= 500 words) with the exact command(s), a table of the checks, and
the npz field list.
