# Astra63 round 3 — a repeatable neural screen on development fits, not reliable food finding

**Three of four fitted brains met the unchanged turn and recording requirements together. All four met the recording and oral-pump screens. In the body, two flies ate after turning both left and right. A third got its mouth onto the food on both sides but never issued the eating command. The fourth missed both lateral starts. All four walked away when food started behind.** These are observations on spent donors, not a successful confirmation. Here a “brain” means a separate fit of the **same** mirror-completed anatomy, not a separate specimen. Eating means a neural pump order during physical mouth contact, not swallowing.

## 1. What I built and why

I went back to the actual failed round-two checkpoints, not the photogenic donor-30 walks. Both old recipes remain failed. I froze **one** candidate, `ja`, after the development neural gate and before inspecting the round-three walks. No per-donor choice of recipe, direction, gain, seed or time cut. Nothing added to the live fly decides its heading, goal, speed or when to eat. Air motion and odor are world inputs. The same full rate brain receives sensory rates and supplies descending and feeding activity continuously. All new fitting code is experimental and opt-in.

* `modes.py`, `relay3.py`, `mb3.py`: perturb the signed, clipped dynamics and inspect actual currents. A small mirrored leg input sometimes left the brain turning with wind disconnected. Clean-wind overshoot was a separate problem; suppressing the most conspicuous instability did not remove it.
* `polish.py`: start from each donor's own r11, limit the direct antisymmetric DNge123 feedback coefficient to .5 by reducing that type's existing output scale, then optimize shared type parameters. Instead of accepting good scores along an evolving training trajectory, restart the entire brain from a common clean equilibration for every candidate. A local 20 ms voltage approximation supplies gradients only. Test each proposal on the full map at 5 ms; no small network controls a walk. This is A, not the additional B contrast pilot.
* `terminal.py`, `joint3.py`, `retention.py`: fit the last MBON gain/bias changes using actual time-resolved pre-clipping voltage. Evaluate **all 30 original fit4 conditions and all nine original recording limits on every terminal proposal**, not just MBON error. Freeze the lowest training score, replay independently and check checkpoint identity. No held turn or walking result enters this selection. The terminal search used its first 1.35× KCab-c/m gain branch on all four. The intermediate steering and inherited training stages are not all constrained fits; the final stage and final held gate are. This distinction matters.
* `parallel3.py`: four independent headless MuJoCo worlds feed four columns of the same GPU brain, one-window causal latency, no inter-world state. `body3.py` audits every trace, including model identity, matched starts, seeded wind meander, requested vs delivered inputs, applied orders, geometry and pump. `figure3.py` plots every trajectory. `seal3.py` is the separate confirmation entry point.

## 2. Evidence and limits

**Observations, not independent tests.** All group summaries use n=4 matched donor/body pairs, donor order 31,32,33,34 and sample SD. Single-donor entries are raw values (one trajectory per condition; no within-pair estimate). Time windows, angles and mirrored sides are not extra replicates. [Development plan and deviations](../../docs/tracks/astra63-round3-dev-PLAN.md). [Raw four-vectors, means and SD](dev3/diagnostics.json). No independent reviewer has checked these round-three results; Claude should review them before interpreting any apparent success or cause. The old engineering review predates them.

### What went wrong in round two

The old r8 and r11 screens had 0/4 and 1/4 wind passes, 2/4 and 0/4 recording passes, **0/4 joint** for each; no old confirmation walks. The fast fits had enough turn in odor, but also clean-air turns. A bilateral odor and JO-off replay is not a test of wind steering. The diagnostic here used a symmetric mean leg frame rather than the moving gate replay, separately applying opposite one-step leg perturbations from a symmetric reference. It tracked a small perturbation through the actual signed Euler update, not just excitatory edges. Float32 overflow in the initial norm required rescaling.

* Fast direct DNge123 self-coefficients 1.124/.587/.581/3.666; late odor-on tangent growth per step 1.115/.995/.995/1.688. After the limit: 1.007/.995/.990/.979. Absolute late turn after a pulse fell from 4.08/~0/~0/3.58 to ≤.002°/s, reversing with pulse side on 31 and 34 before limiting. Paired reduction **1.92 ± 2.22°/s**, growth reduction **.206 ± .339**. Neither beats donor spread. Not proof of a bifurcation, of global stability, or that one cell type explains the failures. Donor 31 still had growth above one.
* In a separate held replay, I replaced each candidate relay group's activity bilaterally with its simultaneous no-wind activity, one group at a time. At +55° clean, original signed yaw 24.5/41.1/2.6/−.9 became −14.1/27.2/1.8/−25.3 without SAD008 modulation (change −19.4 ± 16.1°/s). At +105° the change was −16.4 ± 17.6. Donor 32 still turned 28.3°/s. The other single replacements also left large responses. See both signs, air and odor, in `mode_and_cuts`. No unique odor gate identified. These are analog interventions, not experimental cell silencing in flies.
* The last fast steering stage had no subsequent MBON repair. Fast MBON training loss was 55.37 ± 107.95, including donor 34 near 217. Recalibrating MBONs *on the same fast fits* yielded .441/.002/.237/.439, but extreme gain and offset. A restrained correction missed on 31. Increasing KC gain to 1.8× after A gave KC rest losses 8.46 and 29.31 on 31 and 34 (limit 1.8). That pilot cleared the turn screen but failed joint retention. The final replay-selected fit is a compromise, not a discovery of physiological gain.

### Frozen JA, held still

Identical legs, moving `active-24209-left`, matched air, bilateral adapting .065 and fixed .135, JO off and ±55/105°, separate stronger-side and sugar controls. In .4–1.2 s the +55° adapting condition delivered 17,289.25 vs 8,389.60 spontaneous ORN spike equivalents on the left, C-left/E-right 95.85/1,867.20 vs zero off, legs 2,078.43/2,058.54 (SD zero across fits; expected rate integrals). The held checker verifies both sides and every block. Turn is a **proxy**, `4 × (DNa02 L−R) + (DNa01 L−R)`; subtract same-odor no-JO, then sign by wind direction.

| Development fit | MBON loss | KC rest | +105° fixed yaw °/s | enhancement °/s | oral−dry Hz | wind / recording / pump |
|---|---:|---:|---:|---:|---:|---|
|31|.454|.022|28.83|35.85|33.20|yes / yes / yes|
|32|.069|.053|10.15|3.14|36.35|**no** / yes / yes|
|33|.435|.000|56.39|56.37|33.44|yes / yes / yes|
|34|.253|.042|42.31|39.82|36.82|yes / yes / yes|

MBON loss .303 ± .180. +105° fixed yaw 34.42 ± 19.71°/s, enhancement 33.80 ± 22.28; −105° enhancement 32.66 ± 20.79; +55° adapting yaw 55.98 ± 30.08. All 24 group contrasts exceeded their SD, but 32 missed both the 12°/s and 8°/s thresholds. Stronger-side lean vs equal with wind off 5.86 ± 3.13 / 5.80 ± 3.19 Hz signed. Oral and combined minus dry pump 34.95 ± 1.90 and 33.03 ± 6.28 Hz, each foot alone below threshold. These are the **old** gates applied to development data, not a fresh result.

**Important recording counterexample.** Passing the aggregate loss does not reproduce each recorded rate. MBON18/11/06 odor means 35.20 ± .14 / 23.37 ± 18.06 / 20.11 ± 5.56 Hz vs 35.1 / 63 / 39. All fitted MBON11 gains clustered at 247.94 (SD <.01); MBON06 bias −344.21 ± .93, near soft numerical penalties. Do not interpret the fitted constants as measured or transport them uncritically.

### Closed loop

Body/field seeds 88231–34, 8 mm, ±60°, +11°, +171°, 3 s each. Nominal wind **13° off** the target bearing, reflected with layout, not perfectly aligned with sugar. About 1.8 mm crosswind initially. The world includes the existing seeded meander. A first draft audit incorrectly assumed constant wind; the corrected audit replays every draw, with no physics change. The first 16 traces matched and all rejected a deliberate 1° metadata perturbation. This says nothing about wind realism. No mirror for the single ahead and rear starts; no directional inference from them.

[All trajectories](dev3/ja/walks.png) · [80 individual rows, input integrals and endpoints](dev3/ja/body13.csv) · [paired summaries](dev3/ja/body13.json). Each experiment has four identical starts per donor in every arm: intact, smell reduced to spontaneous, JO blocked without stopping plume transport, differential steering removed with common drive retained, sweet afferents blocked. A stopped meal additionally requires 11 center samples over .2 s within .2 mm of the first sample. Pump integral ≥3 expected spikes/.2 s, applied with a 20 ms delay; tip on disk and ≤.06 mm high at both edges of window. Neither uninterrupted contact nor literal immobility is demonstrated.

Initial raw bilateral mean on lateral trials .06 ± .03. Lateral active minus smell-blocked ORN integrals were +26,730 ± 10,138 left and +26,608 ± 9,993 right; even behind, +25,401 ± 5,202 and +24,196 ± 5,542. Smell reached the receptors. These totals include changes in trajectory and cannot explain a turn. All 80 saved runs passed internal delivery, latency, geometry and order reconstruction checks; maximum reconstructed motor discrepancy 1.72e−7, eat flags agreed. I looked at preliminary intact rows before completing the all-arm audit; these are descriptive, not blinded comparisons.

| Fit | Physical yaw +60 / −60 (°) | Final distance +60 / −60 (mm) | Stopped meals +60 / −60 / +11 / +171 |
|---|---:|---:|---|
|31|90 / −78|.28 / .73|yes / yes / yes / no|
|32|13 / −15|10.59 / 11.04|no / no / yes / no|
|33|80 / −81|1.25 / .57|yes / yes / yes / no|
|34|73 / −73|.46 / .45|no / no / no / no|

Physical yaw +64.09 ± 34.79° / −61.69 ± 31.46° for +60/−60. Mean lateral progress per pair 7.49/−2.82/7.09/7.55 mm. On 34 the mouth was wet at the start of 4/2 windows on the two lateral runs; peak pump integrals 1.54/1.22, below 3. Ahead, 9 wet windows and peak 2.32. No meal even though the body arrived.

| Arm | Lateral progress mm | Matched lateral gain of intact mm | All-layout progress mm | Stopped meals lateral / ahead / rear | Meal fraction per pair, mean ± SD |
|---|---:|---:|---:|---|---:|
|Intact|4.83 ± 5.10|—|.41 ± 2.60|4/8 · 3/4 · 0/4|.44 ± .38|
|No smell|−4.64 ± .79|9.47 ± 5.89|−4.32 ± .53|0/8 · 1/4 · 0/4|.06 ± .13|
|No wind input|−5.28 ± .57|10.11 ± 4.97|−4.82 ± .30|0/8 · 2/4 · 0/4|.13 ± .14|
|No steering|−2.84 ± 1.26|7.67 ± 3.95|−3.46 ± .76|0/8 · 3/4 · 0/4|.19 ± .13|
|No sugar input|2.90 ± 3.86|1.92 ± 1.39|−1.92 ± 2.02|0/8 · 0/4 · 0/4|0 ± 0|

**7/16 intact meals**, all met the stopped endpoint. None in the 32 lateral cut trials, but the paired lateral meal advantage .50 ± .58 does **not** beat spread. Ahead even the steering cut ate as often as intact. Rear progress −14.97 ± .36 mm cancels much of the gain; intact progress across all starts does **not** beat spread. Intact minus cut all-layout meal fractions in table order .38 ± .32, .31 ± .38, .25 ± .46, .44 ± .38. Not a general navigation or feeding result. In particular no-taste also removed foot-driven extension; absence of meals does not isolate the pump.

### Follow-ups after freezing

* [Rear-angle replay](dev3/rear.json): held still, JO off vs mirrored angles with air and both odors, same leg replay. At +179° C left/right 397.08/383.45 expected spikes over .8 s, swapped at −179°, E zero both (SD zero); not the C/E split at +105°. With adapting odor, signed JO-dependent yaw +105/−105° was 45.42 ± 25.38 / 44.53 ± 24.11°/s. At ±140° it was 10.09 ± 7.10 / 9.19 ± 7.36, at ±179° **1.27 ± 1.55 / .70 ± .57**. Fixed odor at ±179°: 1.45 ± 1.73 / .67 ± .46. Not a strong rear-turn command. This does not distinguish a limitation of the assumed JO tuning from a fitted brain limitation, or identify why an individual walk failed.
* [Oral pulses](dev3/contact.json): separately delivered 0–640 ms of oral sugar with or without sustained bilateral forefoot input. The first invocation failed before stimulation (`wet` instead of `mouth` keyword); corrected and restarted. At 80 ms, oral integrals were 115.2 per side (SD zero); with foot sugar, max pump integral **while still wet**, allowing for order delay, was .64 ± .75, 0/4 qualifying. At 160 ms the eventual peak was 4.46 ± 1.41, but only 2.13 ± 1.14 during contact, 1/4. At 320 ms, 6.07 ± 1.51 during, 4/4. Without foot sugar, corresponding during-contact values .12 ± .13, 1.39 ± .45 and 6.05 ± .44. Donor 34 with foot sugar: .33, 1.27, 4.11. A passing steady assay can hide a timing mismatch. These are continuous imposed pulses, not the intermittent physical mouth trajectory and not a reason to extend a command artificially.
* [Pace-target deletion JN](dev3/jn/held.json): **4/4** met wind, recording and pump screens after deleting only the 6.8 mm/s term from the reset-polishing objective. The inherited earlier speed calibration remains. +105° static yaw 48.35 ± 26.21, paired change from JA +13.92 ± 11.57°/s. Donor 32 reached 19.68 with enhancement 12.98; donor 31 was close to failing the clean limit at +55° (~11.8). This is encouraging for removing a redundant target, not proof that doing so helps. It was a post-freeze ablation, not walked, **not** a fallback or alternative for this confirmation. The B contrast training pilot was not taken through terminal selection or evaluated as a candidate once JA cleared the gate; no zero-tilt extension was run.

Engineering checks: archived GPU rerun was **not bitwise identical** (up to 2.34e−5 Hz, <4e−7 mm at 20 windows). CPU serial vs process lanes with identical synthetic rates matched exactly for all four columns. This does not guarantee long trajectories are deterministic. Synthetic launcher resume, stale data and gate refusals plus four sign/feeding and displacement fixtures; motor, feeding and leg regression 42 passed, 8 skipped. No end-to-end execution of the fresh queue yet.

## 3. Provenance and permission ledger

The anatomy is `left_orns+even`, 175,682 rows after completion, full sparse connectivity. Shared type parameters per D-FLY-12, fictive turn fitting D-FLY-13, mirror repair D-FLY-14. Leg scaling D-FLY-7 and speed anchoring D-FLY-10, 150 mm/s arena wind. Original v4 training definitions only, not `check4`. See [round-two sources and caveats](REPORT-round2.md), [literature](../../docs/tracks/what-turns-the-fly-lit.md). No new biological recording obtained in this round.

**Still experimental, not default:** JO cosine drive at 15 Hz and assumed tuning, fitted indirect behavioral supervision, spiking-to-rate actuator transfer, feeding/stop inequalities and the numerical stabilizers, KC/MB compensation and regularization. The fast 84/36 multiplier is inherited **in training only**. It rescales approximate Álvarez-Salvado angle means using a post-hoc walking yaw statistic (Dataverse 10.7910/DVN/0NCLP1), not a measured upwind gain. The 2.1 mm/s sugar comparison is not an isolated tarsal set point. No live speed floor, compass replacement, food brake, heading error, motor override or injected neural drive. Approval needed before adoption. Mirror symmetry is partly constructed. This is supervised behavior in a model, not proof the connectome alone discovers it.

## 4. Claude: commands and sealed rules

[Binding third-round plan](../../docs/tracks/astra63-round3-final-PLAN.md). Keep `confirmation/` unchanged. No donor 35–38 accessed by Astra. Authorize experimental use first; keep the GPU otherwise free. **In the main checkout, Claude only**, after verifying no preexisting outputs or partial checkpoints for these new seeds, use the original v4 environment and unchanged 600-step protocol. Git Bash, one serial background job. Do not run `check4` or a development script on them.

```bash
( set -e; for d in 35 36 37 38; do
    .venv-gpu/Scripts/python.exe -u runs/rate-fit/fit4.py "$d" >"runs/rate-fit/results_v4/seed$d.log" 2>&1
  done ) >runs/rate-fit/astra63-fresh.log 2>&1 & echo $!
```

Wait for successful completion of all four and `.pt` plus `.json` files. **Then from the Astra worktree root**, not main, no other jobs. Run each line separately, inspect log and exit status before the next. The launcher never calls a v4 check. Keep files and working folder unchanged. Do not set `ASTRA63_SEAL3` yourself.

```bash
P=../../../.venv/Scripts/python.exe; D=runs/astra63
"$P" -u "$D/seal3.py" fit >"$D/preflight3.log" 2>&1 & echo $!
"$P" -u "$D/seal3.py" fit --experimental >"$D/fit3.log" 2>&1 & echo $!
"$P" -u "$D/seal3.py" held --experimental >"$D/held3.log" 2>&1 & echo $!
# STOP here. Audit delivery, four hashes and final losses, assay/held.json and each probe.
# Only if valid and walk_gate is true:
"$P" -u "$D/seal3.py" walk --experimental >"$D/walk3.log" 2>&1 & echo $!
```

`seal3/manifest.json` pins inputs and completed outputs; working directory `seal3/<id>/`, results `assay/{held,score}.json`, traces `walk/`. `fit` without the flag is read-only. Resume only a genuine interruption with the same command; disclose partial reruns. Global `runs/astra63/STOP` is checked between subprocesses, not an immediate kill. A changed hash, failed delivery or gate is not an invitation to retrain, drop a donor or try another recipe. Keep all raw negatives. Fresh held legs `active-24210-behind`, ±68/112°, .0825/.151; physical seeds 96335–38, ±78/102/14/166°, 10 mm, 10° tilt, 4 s, five arms. Four independent units. Apply the exact plan including SD rules, ≥3 joint neural passes, physical navigation and cut contrasts, ≥16/32 stopped intact meals across ≥3 pairs and both lateral sides and no taste-cut meals. Require independent plan/result review before any success or causal claim.

## 5. Against the idea and next step

The strongest counterexample is food behind. The other is donor 34: a high sustained oral response in the held assay coexisted with real mouth contacts and **zero** meals. Donor 32 illustrates that a good aggregate fit to recordings need not give useful steering. The wind direction remains informative and food close; neither an odor-triggered upwind reflex nor chance crossings are excluded. These walks do not demonstrate general search, locating a source across wind shifts, persistence after odor loss or swallowing. Preserve the negative controls. If confirmation fails, isolate rear-angle sensitivity and sustained mouth placement against measured responses before adding any further fitting target; do not patch these failures with a heading controller or an easier meal definition.
