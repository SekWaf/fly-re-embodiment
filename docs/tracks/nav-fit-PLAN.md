# Fit the navigation centre to its recordings (written 2026-12-14 08:15, before any nav_fit run)

Why: signal-audit part H and I. Even with a heading peak in the compass, brain F31's steering cells (PFL3) swing 2 Hz with heading. In real flies each PFL3 swings from 1.0 +- 1.8 to 50.6 +- 14.2 spikes/s
(21 cells; recomputed by me from the authors' file). That is the owner's possibility 1 with a number on it: cells firing as they do not in reality. No fit so far had any target in the navigation centre.
Question: **when the navigation centre also fires as recorded, does the brain turn into the wind when it smells food, without being taught to turn?**

Why it can be fitted alone: its 3,126 cells (292 types) get 97-100% of their input from each other. Everything outside is clamped to the rates it has in the repaired whole brain (fit5) in the same condition.
Only per-type numbers of these 292 types may change; the wiring is fixed. Script nav_fit.py, then the numbers go back into the whole brain and everything is measured there.

Conditions: heading peak (EPG, 50 Hz, cosine +-90 deg, STAND-IN) at 8 headings x {no wind; wind from 45 left; from 135 left; from 45 left + vinegar 0.135}. The map is left-right even, so these also serve the mirror side.

Fit targets (recordings of single cell types; heading-tuned ones compared as sorted tuning curves, so no phase is imposed):
| Cells | Target | Source |
|---|---|---|
| PFL3 | each cell's tuning over heading = recorded mean curve, 1.5 to 50.6 Hz | Mussells Pires 2024 ED Fig 6e, data file |
| PFL2 | 4 to 12 Hz over heading | Westeinde 2024 Fig 4f / ED 6, read by eye |
| PFNa | heading x wind table; peak 35 Hz for wind 45 deg on its own side, 2-8 otherwise | Ishida 2025 data file |
| PFNm + PFNp | own-side 45 deg wind +15 Hz, other side not above no wind | Currier 2020 Fig 1E, 3H, by eye |
| hDeltaK, PFGs | size of the heading peak: wind/none 1.18, 1.31; smell + wind / wind 1.40, 1.38 | Lanz 2026 Fig 1f, g, data file |
| hDeltaC + hDeltaK | smell + wind / wind 1.44 | Kathman 2026 |
| ER1, ER3a | as in fit5 | Okubo 2020 |
Assumed, not measured: hDeltaK, hDeltaC and PFGs peaks between 10 and 40 Hz (only brightness ratios exist); EPG peak 50 Hz. Recordings are mostly from females.
No target: FC2, hDeltaA/I/M, and every link out to DNa02. No turn, no behaviour, no DNa02 value is in this fit.

Order: F31 is the pilot. The recipe may be changed on the fit's own loss only, never on the held-out test, and is then frozen and run on F33, F34, F32 (F32 counts, although its smell relay failed).
Calibration gate in the whole brain, per brain: PFL3 mean swing 35-64 Hz (recorded 49.7 +- 14); PFNa own-side peak 25-45 and other-side peak <= 15; hDeltaK smell/wind ratio 1.1-1.7; the fit5 gates still hold;
no cell still moving > 5 Hz after 2 s. A brain that fails counts as not repaired.
Held-out test, exactly as H (not looked at before all four fits are done): peak in, vinegar + wind 45 and 90 deg both sides: turn order toward the wind >= 12 deg/s, >= 8 more than without smell, >= 8 more than with the
shuffled peak. Yes = at least 3 of 4 brains and mean > SD. Anything else is a no.
Second, separate check against a measured effect (not fitted): PFL3 of one side +40 Hz should turn the fly 40 +- 16 deg/s toward that side of the output (Mussells Pires Fig 5h; their PFL3 rate during stimulation is unknown, so only the order of size counts).
If yes -> front/behind walks, with the owner-approved separate compass (2026-11-28) holding the heading. If no -> name the first link whose recordings do not exist; that is where the fly cannot be completed from published data.
Cannot show: that the peak in a real fly sits at the wind's direction; that four fits are four flies; anything about links with no target.

Data downloaded (free, small): Mussells Pires source workbook 0.5 MB, Lanz source workbook 0.3 MB, Ishida ConjDataBridge.mat 14 kB, all in runs/brain-audit/lit/nav_data. Literature report: runs/brain-audit/lit/route_answer.md
(Codex Astra; the PFL3, stimulation, hDeltaK, PFG and PFNa numbers re-read from the files by me with nav_check.py; the rest is as reported).

Recipe change 1 (2026-12-14 08:25, pilot F31, on the fit's loss only; held-out not looked at): the first recipe got stuck at loss 2.99 because the circuit ran away after the fitted 0.5 s. Now the circuit keeps
running between updates and the change over the window is penalised at every update.
Also done meanwhile: brain F33 passes every fit5 gate, settles, and fails the fit5 held-out test (7.8 and 7.2 deg/s toward wind with smell, 6.3 and 6.0 without; needs 12 and +8). Heading peak added: no change (H: no).

Pilot F31 done (2026-12-14 08:45): **recipe frozen** (nav_fit.py as committed, 1200 steps). Whole-brain gate PASS: PFL3 swing 46 Hz (recorded 50 +- 14; before the fit 2), PFNa 26 own side / 0 other side, hDeltaK smell/wind 1.43,
wind cells, DNa02 rest, smell relay, lateral horn and memory outputs unchanged, steady. Held-out test NOT looked at. Remaining brains run unchanged in the order 33, 34, 32; then h_compass.py on all four at once.

Brain 33 (2026-12-14 11:15): whole-brain gate **FAIL by one line**: PFNa own-side peak 23.6 Hz, the gate needs 25-45. All other lines pass (PFL3 swing 46, hDeltaK ratio 1.23, wind cells, DNa02, steady). The gate is not
moved and the recipe is not changed: 33 counts as not repaired.
How not-repaired brains count, fixed now, before any held-out number has been seen: the held-out rule stays as written, all four brains in the count (as already said for 32, and as in staged-fit-PLAN). The result is also
given for the repaired brains alone. With 33 and 32 both not repaired, at most two of four can be "repaired and passing", so a yes here can only be called an observation and needs fresh brains with this frozen recipe
before any claim. A no needs no such extra step for "this recipe did not do it", but with two repaired brains it cannot be stretched to "the wiring cannot do it".

## Result (2026-12-14 15:56): NO
Recording gate: 31 pass; 33 (PFNa 23.6), 34 (PFNa 23.3, 88 unsettled), 32 (PFNa 24.5, 7 unsettled, and its smell relay failed earlier) fail. Checksums unchanged. Deviation: the held-out test ran on the graphics card instead of the
processor (same script; largest difference between the two 0.0005 Hz), and the fourth brain was still running when the first three were read.
Turn toward the wind with the 50 Hz peak, deg/s, smell + wind / wind alone / smell + wind with shuffled peak:
| Brain | 45 deg | 90 deg | Pass (>= 12, >= 8 over each control) |
|---|---|---|---|
| 31 | 0.8 / -0.1 / 1.1 | 0.7 / -0.1 / 1.0 | no |
| 33 | 6.9 / 5.4 / 7.3 | 6.2 / 5.1 / 6.7 | no |
| 34 | 8.4 / 6.8 / 8.6 | 7.5 / 6.9 / 7.7 | no |
| 32 | 4.9 / 4.1 / 5.1 | 3.4 / 3.0 / 3.6 | no |
0 of 4. Smell adds 0.4 to 1.6 deg/s, and the heading peak adds nothing over its shuffled control. So the firing of these recorded cells, as fitted here, is not enough.
Second check (nav_push.py): steering cells of one side +40 Hz turn the fly the right way by 16.6, 8.6, 18.2, 19.3 deg/s (mean 15.7, SD 4.8, n = 4); recorded 40 +- 16 (n = 10). Below one SD of the recording; its PFL3 rate is unknown.
Reading (not tested): each side's 12 steering cells tile all headings, so a 46 Hz swing per cell cancels in the side's sum (turn order moves 1.6-2.9 deg/s over headings). A net turn needs the goal signal (FC2) to favour one side, and no
target here says how steering cells answer a goal. Such a recording exists: PFL3 firing by heading AND goal (Mussells Pires 2024, data file). It was not used.
