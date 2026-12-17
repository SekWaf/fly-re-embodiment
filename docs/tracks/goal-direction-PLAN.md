# Where does the goal peak point in real flies? (written 2026-12-15 16:00, before opening any recording)

Data: Kathman et al. 2026 (Nature Communications; zenodo 20053990, "2p data structs.zip", 789.2 MB, CC-BY, owner's yes 2026-12-15 15:51), in ~/.cache/fly-reembodiment/data/kathman2026. Imaging of VT062617 cells (hDeltaK, perhaps hDeltaC) in walking tethered flies.
Wind turns with the fly (closed loop), vinegar is switched on and off. Already in the paper (not mine): the peak hardly moves when the fly turns (correlation with heading 0.04, 196 trials, 14 flies; p = 0.22) and does not follow a 90 deg wind shift within seconds (8 trials).
Why it matters: in our repaired brains nothing sets where the goal cells point; three of four point to the wrong side. Anything used as a new target must be measured (owner's rule), not guessed.

## Questions
1. Do I read the files correctly? Reproduce: correlation between peak position and heading close to 0 (mean |r| per fly < 0.3), odor raises the peak.
2. Within a fly, what fixes the peak's place during smell: (W) one fixed place relative to the wind, the same in every trial; (D) the direction the fly walks relative to the wind in that trial; (N) neither?
3. Is there a common zero point: is the offset between peak and wind (or walked direction) the same in all flies?

## Measure, fixed now
Trials: wind on, closed loop, vinegar on as a pulse (no plume, no wind shift). Peak place = angle of the sum over columns (8 columns = 360 deg, the authors' convention), activity smoothed over 1 s. Peak present = peak minus opposite above the trial's pre-odor mean + 2 SD for at least 1 s during odor.
Per trial one peak angle T (circular mean while present, during odor) and one walked direction H relative to the wind (circular mean of heading from the wind position, same samples, only while walking > 1 mm/s). Flies with at least 5 such trials. Sign of T against H unknown: both tried, one sign for all flies, and the shuffles try both too.
W: mean over flies of the length of the mean vector of T, against shuffles in which each trial's columns are rotated by a random amount. D: same for T - H (better sign), against shuffling H among the trials of the same fly. 10,000 shuffles, one-sided.
Result rule: D if its p < 0.05 and its length is above W's; W if its p < 0.05 and D is not met; otherwise N. Question 3: Rayleigh test on the flies' mean offsets, p < 0.05.

## What each result allows
- W or D with a common zero: the direction itself is a measured target.
- W or D without a common zero: only "the peak stays put when the fly turns and the wind stays" is a measured target (the peak must move with heading + wind side, not with heading alone). That the place means "upwind" is then NOT measured.
- N: no target. The owner is told so and nothing is taught.
Cannot show: anything about FC2 itself; the recorded cells are upstream of it. Females, tethered, calcium not spikes. Held-out check: none, the data set is used once.

## Added after seeing the file layout, before any direction was computed (2026-12-15 about 16:05; commit order shows it came before the run)
- Files: 30 flies of the VT062617 line (used here) and 13 of the 52G12 line (other cells, not used for the answer). Columns = the first 8 regions (the 9th is the whole-structure average). Heading relative to the wind = the tube position, as in the authors' code (upwind speed = cos(position) x speed).
- Trials: closed loop, wind, at most 2 odor onsets, no plume, no wind shift.
- Extra control, because a hand-drawn column that is simply brighter would look like a fixed place: W counts only if it also holds after subtracting each column's own pre-odor mean of that trial, and the same test on the red channel (a dye that does not report activity) is reported beside it.
- The method itself is tested first on made-up peaks put on the real trials: W planted, D planted, N planted (noise SD 35 and 60 deg).

## Result (2026-12-15 16:15, before the independent check)
- Method check on made-up peaks (noise 35 / 60 deg): planted W and D found 40/40 each, planted nothing called something in 7.5-10% of tries.
- Q1: odor raises the peak in 21 of 27 flies; correlation peak - heading 0.09 (mean |r| per fly 0.20): as published.
- Q2, 19 flies, 271 trials: one fixed place per fly: 0.50 against 0.26 by chance, p = 0.0001 (own pre-odor level removed: 0.47, p = 0.0001). But the dye that does not report activity shows the same, more strongly (0.77 against 0.36, 10 flies, 65 trials). So the fixed place cannot be credited to the cells' activity. Link to the direction walked relative to the wind: 0.48 against 0.46 by chance, p = 0.11 (0.25 with the level removed).
- Q3: no common zero between flies (p = 0.18 and 0.89).
- Verdict by the written rule plus the control added before looking: NO measured direction. Nothing is taught from this.
- Added afterwards (exploratory, goal_slope.py): turns of 30-150 deg within 2 s while the peak is on, 10 flies, 101 turns: the peak moves 0.06 deg per deg of turning (95% CI -0.01 to 0.13). Agrees with the paper: it stays put.
- Our brains in the same situation (stay_put.py, OBSERVATION, n = 4): hDeltaK's peak stays put in 32, 33, 34 (0.97, 0.91, 0.98) but moves with the heading in 31 (0.34). In all four it sits at the same columns wherever the wind comes from (agreement with the wind 0.01-0.05); FC2 likewise 0.09-0.26.

## Independent check (Codex Astra 6.2 high, 16:18): PASS WITH CORRECTIONS, all worked in (16:22)
- Corrected: the dye control is a warning, not a veto (fewer flies, own peaks). Right wording: in real flies the peak comes back to a similar place within a fly; whether the cells or uneven brightness cause that stays open.
- Sharper analysis it asked for (goal_decode.py; each trial predicted from the fly's other trials, same frames for all channels): peak place predicts the walked direction relative to the wind no better than shuffled trials: 0.34 against 0.29, p = 0.14 (19 flies, 262 trials); last 3 s of odor 0.33 against 0.31, p = 0.35; with the dye signal removed p = 0.14 and 0.35. Guessing the fly's usual direction does far better (0.69). A made-up link with 35 or 60 deg of noise is found 100% of the time, 90 deg 73%.
- Wind shifts: only 2 usable trials, says nothing.
- Cannot rule out: the compass may take a new zero in every trial, which would hide a true link. That needs a compass recording in the same flies.
- Our brains, now compared at each fixed heading over four wind directions (OBSERVATION, n = 4): the goal cells FC2 ignore the wind in all four (0.90, 0.96, 0.87, 0.89 of 1), hDeltaK too (0.97-1.00).
- FINAL: no measured goal direction exists in this data; nothing is taught from it.
