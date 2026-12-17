# Where does the food signal stop? Signal audit PLAN (2026-12-14, written before any run of it)

Owner, 2026-12-14 00:14: check exactly what goes into and comes out of the brain; if the food information arrives as in a real fly and
nothing happens, decide between (1) something is wrong: conversion error, or cells firing as they do not in reality, and (2) that is what a
real fly does. "Finding food" = matched pair, food in front vs behind, nothing else different; must still find it when behind, and do
better when the food can be smelled than when it is there but cannot be detected until arrival; plus the owner's own eyes. "A final
conclusion need to be supported by significant results."

## Format (from the code, not a result)
IN, every 20 ms, one rate in Hz per sensory cell, 4,039 cells: smell cells (type x antenna; resting rate + vinegar response, adapting),
antennal wind cells C/E (15 Hz x cosine of wind direction), sugar cells (feet 120 Hz, lip 80 Hz, only on contact), leg sensors.
OUT, every 20 ms, Hz: DNa02, DNa01 (turn: left minus right, 4 and 1 deg/s per Hz), DNg97, DNg100 (walk), mouth, neck and pump motor cells.
Nothing else crosses: no food position, no wind angle, no score.

## Brains
R = fitted to cell recordings only (v4 seeds 31-34). T = the same four, then taught turning, pace, feeding (Astra round 3, "ja").
Fresh seeds 35-38 belong to the sealed test and are not opened here. R vs T shares parents: matched pairs, n = 4.

## A. Does the food information get in? (body in the real arena, both headings)
Independent recomputation from positions only (own code, not the model's audit): odor at each antenna, wind direction relative to the
head -> expected rates -> compare with the rates the brain's sensory cells actually had. Pass: every window within 0.1%.
Sign controls: food/wind on the other side must swap the antennae; smell off and wind off must be flat.
"Is it food?": the relay-cell pattern to vinegar must be nearer (correlation) to itself across strengths than to any of the other odors
we have receptor data for; report which receptor types carry it.

## B. Do the orders reach the legs? (no brain)
Feed the decoder made-up rates: DNa02 left minus right 0, +-2, +-5, +-10, +-20 Hz, at walking cells 0, 6, 12 Hz, and DNa01 alone; 4 body seeds,
2 s each. Pass: turn direction right every time, turn rate within 25% of requested above 10 deg/s, speed monotonic, mirrored.
B2 (whole output chain): a made-up perfect order "turn toward food at 60 deg/s until facing, walk" must reach food from behind in all
4 bodies. This is a test of the legs and the arena, never a fly.

## C. Where inside does it stop? (fly held still, R and T, n = 4 each)
smell (none / vinegar 0.135 both antennae) x wind (none, from 0, +-45, +-90, +-135, +-166, 180 deg), leg sensors replayed from one walking run.
For every cell type three numbers (Hz, 0.4-1.2 s): smell effect (with minus without, mean of sides); wind side effect (left minus
right cell, wind left minus right, no smell); combination (side effect with smell minus without). A type "carries" a signal when |effect|
>= 1 Hz and > SD over the 4 brains, same sign in all 4. Layers = fewest strong connections (>= 1% of a cell's input) from the sensory cells. Report
where each signal is last carried before DNa02, per layer, in R and in T.
Compare with recordings from real flies that were not used in the fit (list frozen in the section "Real values" before looking).

## D. Is the break upstream or downstream? (held still, replacement)
For each candidate layer, in R brains: force that layer's cells to the rates the T brain has in the same condition. If the turn cells then
turn (>= 12 deg/s toward the wind), everything after that layer works in R and the fault is before it. Control: force the rates of the
mirrored condition; the turn must flip. Also the reverse (R rates into T must stop the turn).
Also: how far teaching moved the cell numbers from the recordings-only fit, and in which types.

## E. Food in front vs behind (walking; the owner's test)
Same start point, 10 mm downwind of the food, same wind and plume draws, same body seed; only the starting heading differs: 15 deg off the food
or 15 deg off straight away from it, each with its mirror image. 12 s. Arms: smell; food there but smell blocked (taste on arrival still works);
wind sense blocked. Brains T and R, 2 plume draws each. Measures: reached (a foot or the mouth on the sugar), ate (pump order with the mouth
on sugar), time, closest distance, and path straightness toward food.
Rule, per heading: reached(smell) - reached(no smell) over brains, one-sided exact sign-flip p < 0.05 and t-test p < 0.05. Four brains cannot
reach p < 0.05 on the exact test (best 0.0625), so E on these four is an observation; a success claim needs >= 8 fresh brains with a
frozen recipe. A failure needs no such bar: it is reported as it is.
Then the owner's eyes: typical (median) pair as video, smell and no smell, not labelled which is which until he has answered.

## F. What would a real fly do here? (the owner's possibility 2)
The published walking model fitted to real flies (Alvarez-Salvado 2018, our WindNavigator code) in the same arena, same starts, 1,000 walkers per
arm: share reaching food from in front / behind, with and without smell. Plus published counts. If real flies would fail from behind too,
our fly's failure is not a fault; if they succeed, it is.

## G. If behind fails in E (single changes, T brains, behind only)
G1 noise: sensory cells drawn as random spikes (Poisson, same mean) instead of exact rates. G2 stronger rear-wind cue: while the wind is from behind,
feed the side-wind pattern of the same side (test only: asks whether the brain turns if the cue is clear). G3 24 s instead of 12.
Read: G2 works and baseline fails = the brain's answer to the rear-wind pattern is the weak link. G1 works = missing noise.

## Deciding
- A or B fails -> conversion error; fix, rerun.
- A, B pass, signal stops inside and real cells there are recorded as responding -> the model's cells are wrong there (possibility 1).
- A, B pass, the turn order is absent, and F says real flies do not go either -> possibility 2.
- No recording exists at the break -> say so; it stays undecided.

## Cannot show
Four fits of one wiring map are not four flies. The rate and shape of the wind cells are assumed. C and D are about this model; a real circuit
is only implicated where a real recording is compared. One independent review at the end (owner rule).

## Real values (frozen before C is read)
Frozen 2026-12-14 00:45, before opening any C result (the C files existed, unread). Source: runs/brain-audit/lit/answer.md (Codex Astra literature
search; figures read by eye are approximate; not re-checked by me).
- Wind, strongest direction: PFNa about 17 Hz change (Currier 2020, n = 6), PFNd about 4, PFNv about 2. Match = 8 to 34 Hz in PFNa.
- LAL138 (Okubo's WL-L): rest 31 +- 12.6 Hz; wind at 60 deg raises the cell on the far side (+4 to +35) and lowers the near side (-23 to +1), n = 11.
- WPN: rest 8.4 Hz, near side up, far side down. Only if the cell type can be identified in our map.
- DNa02/DNa01: were fit targets, so no test. No recordings exist of smell + wind together in hDeltaC/K, FB5AB, FC2, PFL3, DNa03: a break there stays undecided.
- Smell input: Or22a (DM2) and Or85a (DM5) weak or silent to 5% vinegar, Or42b (DM1) about 42 Hz, Or92a (VA2) 16-24, Or59b (DM4) 23-25 (Faucher 2013). Our table gives DM2
  157 and DM4 164 before its dose filter: an input error to test in C (corrected-vinegar column).
- Behaviour: straight behind the wind the average signed turn is about 0 in real flies too; they break the tie with spontaneous turns of 30 +- 10 deg every
  0.75 +- 0.17 s (Demir 2020), absent from our brain. 56% of 66 flies reached a vinegar source in wind, about 0% with wind alone (Alvarez-Salvado 2018); 60% of starved flies
  found 25% vinegar in 10 min, 19% of fed ones (Ko 2015).

## Added 2026-12-14 01:10, after reading C (deviation, written before the runs below)
C showed the first smell relay far below the recordings it was fitted to (R and T alike). New questions:
- C2: can the relay alone reach those same 13 relay recordings with the same wiring? relay_fit.py, 4 start seeds, same targets as fit4.py, vinegar only
  watched. Pass: median error of the 13 points <= 30% in all four. If it passes, the fault is our all-at-once fit, not the wiring or the model's form.
- D changed: the planned layer swap R <-> T still runs. Added arm: repaired relay inside the R brain, nothing else changed: do vinegar relay rates move to the
  published relay rule, and does the smell signal at DNa02 change? (Cells after the relay were fitted to a broken relay, so no improvement there is promised.)
- Real-fly model without its spontaneous turns (f_noturns.py): does it still find food from behind?
Error found in B: turns of 20 deg/s or less come out at about 55-60% while walking (n = 4 bodies); over 40 deg/s 79-98%. Direction always right. B's 25% rule fails for small turns.
E runs 4 -> 6 body processes, 24 trials at a time; no change to the trials.

## C2 result and fix (2026-12-14 01:50)
PASS 4/4: median error of the 13 relay recordings 18, 6, 6, 14% (max 30-31%); in the v4 brains the same points are 3-15x too low. So the v4 fault is the all-at-once fit.
Defect found: run on for 2 s, seed 32 drifts by up to 200 Hz and seed 34 by 6 Hz (31: 0.2, 33: 0.1). Fix before any use, all four alike: relay_settle.py continues each fit with
1.2 s runs and a penalty on drift; fit5 uses those. Gate added: median error <= 30% and drift from 1.2 to 4 s <= 1 Hz.
Real-fly model without spontaneous turns (f_noturns): behind with smell 0/1000 (36% with them, 60 s); in front 51% (53%).

## D result, and G4 added (2026-12-14 02:25, before G4 runs; brain T31's E walks had been read: behind 0/4 in every arm)
D (n = 4 pairs, turn order toward 45 deg wind with vinegar, deg/s): R -0.8 +- 0.1; R with the cells two steps from the wind cells forced to T's rates 25.4 +- 13.9, and
-25.9 +- 13.9 with the mirrored wind's rates (flips); other layers 1.7 to 7.2. T 38.2 +- 22.6; T with R's rates in that layer -2.1 +- 1.1. So everything after the second step
works in R, and that layer is where the recordings-only brain loses it. That layer holds 9,476 cells; it does not single out a cell type.
**G4 spontaneous turns (diagnostic, not a fly we claim):** random turn pulses added to the DNa02 readout: 30 +- 10 deg each, every 0.75 +- 0.17 s, left or right by a coin
(Demir 2020), blind to smell, wind and food. Arms: turns + smell, turns without smell; front and behind; same seeds as E and the same turn draws in both arms. Question: is the missing
tie-breaker what stops the fly finding food behind it? Yes if reached(turns + smell) > reached(turns, no smell) and > reached(smell alone) from behind, mean > SD over 4 brains
(observation level, as E). Not yes if turns alone do as well: then it is only chance. G1 (random sensory spikes) and G2 (clear side-wind cue) as planned, behind only.
Run order: after E on T. A real fly would need these turns to come from its brain; adding them by hand would be a stand-in and needs the owner's yes.

Relay 32 did not settle (loss stuck near 1.8 after 450 more steps, one target 95% off). Replaced by a new random start (seed 132), chosen on calibration targets only; recorded as relay "32".

## E result on the four taught brains (2026-12-14 04:00; observation, 4 brains, 16 trials per arm and heading)
Reached, smell / food there but smell blocked / wind blocked: front 16 / 13 / 13 of 16; behind 0 / 0 / 0 of 16. Ate, front: 14 / 11 / 7.
Front, smell minus no smell per brain: .50 0 .25 0 (mean .19, SD .24; exact p .25, t p .11): NOT significant. Behind: no difference in any brain. In every behind arm the fly
walks away (median end ~74 mm from the food). The owner's definition is not met by these brains. Front success without smell is high because the fly starts 15 deg off the food and walks straight.
Relay "32", replacement start 132: accurate but still drifts 20 Hz between 1.2 and 4 s, so it FAILS the <= 1 Hz gate. Settled a second time (same script, 250 steps); if it still
fails, brain 32 is reported as "not repaired".

## G result (2026-12-14 06:40; observation, taught brains 31-34, 16 trials per arm and heading, 12 s each)
Reached food from behind: 0/16 in every arm (random turns + smell, random turns without smell, random sensory spikes, clear side-wind cue). G4 rule: NO. With random turns the fly
ends nearer (34 mm with smell, 44 without; per-brain gain 4.7 -1.9 4.9 14.0, mean 5.4, SD 7.5 = less than the spread), and from in front it does worse (7/16 with smell, 6/16 without, against
16/16 with no random turns). So random turns alone are not the missing piece. Clear side wind turns the fly ~73 deg in 2 s, but it needs 165.
**Fairness note, missing from the E text:** the real-fly model in the same 12 s reaches food from behind in 19% of tries with smell, 2.5% without (60 s: 36% and 5%). 0 of 16 has a 3% chance if our
fly were as good as that model (trials treated as independent, so optimistic). Any later walking test from behind needs longer walks or many more trials: 12 s x 16 could not show a real-fly-sized success well.

## Fit5 brain 31 (2026-12-14 06:40)
Passes every calibration gate (relay 24%, lateral horn .60, MBON .23, LAL138 31 -12/+20, PFNa +17, DNa02 19, one-sided smell 13.5) and settles (no cell still moving after 2 s).
Held-out smell + wind: 0.9 and 0.7 deg/s toward wind at 45 and 90 (needs 12): FAIL. Kenyon cells still far too strong on average at vinegar 0.135 (15 Hz mean).

## H. The compass (written 2026-12-14 07:00 before any H run; prompted by looking at brain 31)
Seen (cx_look.py, observation): the heading cells (EPG) fire 0.4-0.8 Hz in all nine brains R, T, F31, with no peak anywhere on the ring. In a real fly they always hold one
peak of activity at the current heading, and the published route for smell + wind (Matheson 2022) compares wind with that peak. So no brain here can use that route.
Question: with a real-like heading peak present, does the recordings-only repaired brain F turn toward the wind when it smells vinegar, untaught?
Setup: h_compass.py. Fly held still, legs replayed, as C. EPG (46 cells; EPGt left alone) clamped to a cosine bump, +-90 deg wide, ring order from the wiring (glomerulus
groups linked EPG -> PEN -> EPG). Arms: bump at 8 headings; same rates shuffled across EPG cells (control); no clamp. Each x wind 45, -45, 90, -90 x vinegar 0 and 0.135.
Peak 50 Hz (primary) and 100 Hz; the true peak rate is UNVERIFIED. Input check: ring order must run monotonically through the glomeruli on each side.
Measure: turn order toward the wind (mirror-corrected, averaged over 8 headings). Pass per brain: >= 12 deg/s with smell, >= 8 more than without smell, and >= 8 more than shuffled,
at 45 and 90. Overall yes: >= 3 of 4 F brains and mean > SD. Against: anything else. Also reported: PFN, hDeltaC, PFL3 tuning to heading, to find the next break.
The clamped bump is a diagnostic stand-in, not a claimed fly (the owner approved a separate compass model on 2026-11-28, which is a different thing).
Cannot show: a no does not clear the compass, because the cells after it have no recordings in the fit.

## H result, brain F31 (2026-12-14 06:40; 1 of 4 brains)
NO. With the heading peak in (50 or 100 Hz) the smell + wind turn stays 0.7-1.0 deg/s, the same as shuffled and as no peak. The peak was delivered (EPG swing 44 Hz) and passes to PEN 7, Delta7 9,
PFNd 4, PFL3 2 Hz of heading tuning, but hDeltaC .3 and FC2 .1 Hz: it dies in the fan-shaped body. The turn order moves by only 0.1-0.2 deg/s over all headings, so PFL3 tuning does not reach it
either. So a silent compass is at most one of several breaks. The compass idea alone is not the explanation for F31.

## I. What can move the turn cells? (written before the run; observation, maps the last step)
i_drive.py: fly held still, vinegar on, no wind. Add cells of one type on one side at their own rate + 20 Hz (clamped; the other side clamped at its own rate), then the mirrored arm. Types: the published
steering inputs PFL3, DNa03, LAL138, plus the 12 types with most synapses on DNa02. Brains F31, R31-34, T31-34. Measure: turn order (left push minus right push)/2. "Can steer" = at least 12 deg/s.
If PFL3 cannot steer, no compass, real or separate, can turn this fly through it, and the output side needs recordings too.

## I result (2026-12-14 07:10; observation, 9 brains, one push each)
Pushing PFL3 by 20 Hz on one side moves the turn order 6-8 deg/s in F31 and all four R brains (DNa02 changes by only ~1.5 Hz), and 4, 10, 25, 57 in T32, T31, T33, T34. The side is right: PFL3 cross over, so
left cells turn the fly right. No recordings-only brain reaches 12 deg/s for any of the 14 types (best: AN03A008, an ascending leg-sense type, ~10-12). LAL138, the recorded wind cell, moves it 0.1-0.4.
Reading: in recordings-only brains the last step into the turn cells is correct in sign but weak, and the one repaired wind cell type has almost no path to them. Teaching raised those gains (3 of 4 brains).
Not settled: the real size of PFL3 -> DNa02. No target in the fit fixes it. The separate compass model (PFL3 left/right differ by ~5 Hz) would give about 2 deg/s through these brains, as seen on 12-05.
