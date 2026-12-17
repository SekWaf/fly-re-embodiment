# Roadrunner resting firing, held still - PLAN (2026-12-10 03:20 PT, orchestrator draft)

## Why
The walking leg-sensing test failed because the brain barely orders walking (docs/tracks/leg-loop-PLAN.md Result;
runs/orchestra/r6/answer-V-forward.md): the decoded walking cells DNg100 (BDN2) and DNg97 (oDN1) fired 1.75 +- 0.29 Hz
with smell and 0.35 +- 0.21 Hz without (filtered mean over all four cells, 4 seeds). Roadrunner (RRN, FlyWire type
CB0257, one cholinergic pair; upstream forward-walking cell) is the only cell on this path with measured spike rates:
about 6 spikes/s at rest (individual fly means ~2-10) and 11.8 +- 0.7 spikes/s while walking, whole-cell, 13 cells in 13
flies (Dallmann et al. 2026 bioRxiv 2026.01.04.697356, Fig. 4b-e; runs/orchestra/r6/answer-W-dnrates.md).
Under the Locked owner rule of 2026-12-07 ("anything caused by chemicals that exist when a real fly is in reality are
not made up": resting firing may be modelled when sized from measurements), giving RRN its measured resting firing is
allowed. The model currently has no resting firing on RRN. The walking rate (11.8) is NOT imposed: only rest.

## Question
Held still, does giving both RRN cells their measured resting firing raise the brain's own walking command
(DNg100 + DNg97, both sides) above the no-rest condition, and does the brain still modulate it with smell?

## Arms (one factor at a time)
Same brain, settings, seeds and smell levels in every arm (manifest runs/hungry-pilot/active-24001/manifest.json,
held-still assay scripts/still_fly_smell_sides.py extended by the builder; level 0.17 as in earlier held-still tests).
- RRN rest: off (0), 2 Hz, 6 Hz (measured mean), 10 Hz (measured upper individual mean). 2 and 10 bracket the
  measured spread; 6 is the main arm.
- Smell: none, both antennae equal. (No direction claim is made, so no left/right arms; per-side rates are reported.)
- ~~Seeds 301-308 (8 development seeds, unused so far). 2 s per trial after the usual settling.~~ (replaced, see Pre-run deviations)
- Total 4 x 2 x 8 = 64 held-still trials.

## Implementation (builder, off by default)
A config option `resting_firing` = list of {type, hz, source} applied as independent Poisson spike trains that make each
listed cell itself fire at the given rate when it gets no other input (calibrated so the output spike rate of the
target cell, measured with all other input off, is within 10% of the requested rate; report the calibration).
Default empty: with it off, behaviour must stay byte-identical to the current source (check on one seed/arm).

## Measures
- ~~Input check (rule 4): RRN spikes/s per side in each arm. Required before reading outputs: in the 6 Hz arm with no
  smell, each RRN cell 5.4-6.6 Hz mean over seeds; off arm below 0.5 Hz.~~ (replaced, see Pre-run deviations)
- Outputs: DNg100 and DNg97 spikes/s per side; their four-cell mean; the decoded forward drive using the current
  (hand-set, 25 Hz span) decoder, labelled as such; BPN/Bolt types and P9 (DNp09) rates descriptively.

## Pass rules
- P1 (rest raises the command): four-cell mean, 6 Hz minus off, no smell, > 0 in >= 7/8 seeds and mean difference larger
  than the SD of the paired differences.
- P2 (brain still modulates it): in the 6 Hz arm, both-smell minus no-smell four-cell mean > 0 in >= 7/8 seeds and
  larger than its paired SD.
- Dose (descriptive): monotonic order off <= 2 <= 6 <= 10 on the seed means.
- Counts against: P1 difference not larger than its SD, or ~~rest abolishing the smell effect (P2 fails while it held at
  off, i.e. both-minus-none at off passes the same rule).~~ (replaced, see Pre-run deviations)

## What it cannot show
Held still, no body: it does not show walking speed, which still depends on the hand-set decoder span (an unmeasured
edge number the owner must decide). It does not show that real flies' DNg100/DNg97 firing matches (their natural spike
rates are UNVERIFIED). It does not test RRN's walking rate or what raises it. Development seeds only.

## Builder notes

Calibration registered before running. Use seeds 201–203, 2 s each, with the same MaleCNS graph and manifest settings. Use zero odor with the manifest's spontaneous ORN input for the no-smell arm, and separately turn off ORN drive and clamp recurrent RRN inputs to check isolated firing. Compare the per-cell 6 Hz means to 5.4–6.6 Hz. Report all three dose means and sample SDs as engineering observations. These short runs exclude the registered test seeds.

### Identity and excitatory paths

The pinned MaleCNS v1.0 annotations bind `cell_type=CB0257` (native type `CL249`) to left `558868` and right `525015`. Both are acetylcholine by consensus. The targets are DNg100 L `10045` / R `10056`, DNg97 L `13805` / R `230783`, DNp09 L `10783` / R `11177`, and DNa02 L `523769` / R `10360`. The 32 published Bolt crosswalk candidates have native types `CL208`, `CL209`, `SMP459`, `SMP460`, `SMP461`, `SMP467`, and `SMP468`. The runner selects the crosswalk's body IDs, since some types contain additional cells. [Erginkaya et al. 2026 crosswalk](https://github.com/MertErginkaya/DopaMeander/blob/main/DopaMeander_connectivity.R#L81-L86)

Enumerated simple directed paths on the pinned published graph with annotated endpoints and a positive FastBrain transmitter sign on every edge. Rank by fewest hops, then strongest weakest edge, then largest total synapse count, then numeric body IDs. The table lists the top five for each source and target. Relay labels carry their body IDs, `direct` is a one-edge path, and numbers are raw synapse counts ordered from source to target. Longer paths were enumerated through three hops. For every pair, the five leading paths fit within two hops. This is an anatomy observation, not a test of transmission or behavioral cause.

| RRN | Target | Paths at 1 / 2 / 3 hops | Five leading paths and edge counts |
|---|---|---|---|
| L `558868` | DNg100 L `10045` | 1 / 68 / 8302 | direct (2), VES088 `12988` (133, 53), CL311 `10487` (25, 51), CL264 `11813` (22, 111), CL264 `522325` (19, 92) |
| L `558868` | DNg100 R `10056` | 0 / 61 / 8127 | VES088 `12988` (133, 39), CL311 `10487` (25, 47), CL264 `11813` (22, 98), CL264 `522325` (19, 121), GNG104 `519567` (17, 10) |
| L `558868` | DNg97 L `13805` | 0 / 39 / 5349 | GNG104 `10103` (52, 87), GNG104 `519567` (17, 70), CL208 `18752` (8, 104), CL333 `12380` (8, 16), SMP469 `512910` (7, 54) |
| L `558868` | DNg97 R `230783` | 0 / 46 / 6310 | GNG104 `10103` (52, 83), GNG104 `519567` (17, 104), VES007 `519877` (52, 11), CL208 `18752` (8, 44), SMP469 `512910` (7, 47) |
| R `525015` | DNg100 L `10045` | 1 / 67 / 8604 | direct (3), VES088 `11413` (166, 83), VES088 `12988` (34, 53), GNG587 `11920` (45, 33), CL264 `11813` (21, 111) |
| R `525015` | DNg100 R `10056` | 0 / 57 / 8299 | VES088 `11413` (166, 60), VES088 `12988` (34, 39), GNG587 `11920` (45, 28), CL264 `11813` (21, 98), GNG104 `519567` (16, 10) |
| R `525015` | DNg97 L `13805` | 0 / 40 / 5795 | GNG104 `10103` (49, 87), GNG587 `11920` (45, 64), VES007 `513163` (42, 21), GNG104 `519567` (16, 70), CL333 `12157` (11, 11) |
| R `525015` | DNg97 R `230783` | 0 / 44 / 6109 | GNG104 `10103` (49, 83), GNG587 `11920` (45, 101), GNG104 `519567` (16, 104), CL333 `12157` (11, 10), VES089 `578647` (5, 206) |

### Model and scoring choices

`resting_firing` is optional and defaults to an empty list. Each enabled entry binds the canonical MaleCNS type to a measured output target and preserves the source in the parts ledger. At each 0.1 ms integration tick, a target receives an independent 16 mV pulse with probability `p = hz * dt / (1 - 22 * hz * dt)`. In the isolated model a pulse crosses threshold on the next tick. The mean interspike interval is the mean geometric wait `1/p` plus 22 unavailable ticks. This preserves the standard refractory period in isolation. The separate random stream preserves existing sensory draws, and matched trials share the resting draws across odor conditions. The voltage pulse and Bernoulli implementation are model choices. The source measures resting spike rates. [Dallmann et al. 2026, Fig. 4b–e](https://doi.org/10.64898/2026.01.04.697356)

The referenced held-still script restores the brain and ORN state and begins counting immediately at stimulus onset. It defines no separate settling interval. The runner preserves that behavior for the 2 s windows. `none` sets zero odor on both antennae and retains the manifest's spontaneous ORN rate. The scorer applies the off-arm input ceiling in that same no-odor condition and shows RRN rates for all arms. Dose order is described separately for each odor condition. ~~ORN and DM1/VA2 receptor counts are logged per side for inspection.~~ (replaced, see Pre-run deviations). The native `WalkingCommandReadout` uses the manifest's 25 Hz span, its filter, and native actuator curve. The runner records the mean and final decoded actuator request. The frozen pass rules above are retained.

### Calibration observation

Each side's rate is mean ± sample SD over three 2 s windows. The no-odor manifest and isolated runs gave identical counts at each dose and seed. Counts below are ordered by seed 201, 202, 203.

| Requested Hz | L spike counts | L Hz | R spike counts | R Hz |
|---:|---|---:|---|---:|
| 2 | 4, 3, 4 | 1.83 ± 0.29 | 3, 7, 5 | 2.50 ± 1.00 |
| 6 | 15, 12, 17 | 7.33 ± 1.26 | 15, 19, 11 | 7.50 ± 2.00 |
| 10 | 24, 17, 27 | 11.33 ± 2.57 | 24, 24, 16 | 10.67 ± 2.31 |

The three-seed 6 Hz means miss 5.4–6.6 Hz on both sides, including in isolation. Identical counts with and without the background circuit input are consistent with finite Poisson sampling. Equal counts do not rule out individual spike timing effects. The analytical mapping was kept at the requested expected isolated rate, with the original calibration seeds and 64-trial input thresholds. This calibration observation cannot establish a bias in the expected isolated rate, predict whether the eight registered seeds meet the input gate, or show a downstream effect. Natural firing rates for the downstream DNg100 and DNg97 cells remain UNVERIFIED.

### Disabled byte comparison and engineering checks

Compared the explicit empty setting `resting_firing=[]` to the unmodified source at HEAD `7b2e4809a1db021e132e0128890fa91ffd9d35b6`, extracted with `git archive` into a temporary source directory. Each smoke used the same simulation inputs in both copies. The held-still case used seed 211 and odor 0.17 bilaterally. The walking case used the registered leg-loop settings for `legs_off_active`, seed 24204, bearing left.

| 0.2 s smoke | Compared payload | Bytes | Shared SHA-256 |
|---|---|---:|---|
| Held still | Full spike-count matrix, 10 windows × 166,701 cells | 13,336,208 | `c1d919cc45f48b636d916b929b3e06c7c57f40aae27b0138a65bde9ee11f8f9a` |
| Walking, legs off | All 10 `trace.jsonl` rows | 35,576 | `209c92b9628703379291349bdab9f438ecc3c6a8b826c585034980de5479cc44` |

The walking `metrics.json` matched for every simulation field. Three fields derived from wall-clock performance differed. The short smokes establish equality for these settings and windows only. Synthetic scorer fixtures exercised PASS, FAIL, failed RRN input, missing RRN input, and missing trial. The three invalid cases wrote INVALID. The queue was checked with mock workers for staggered starts, scoring after worker failure, and clean-directory enforcement. The independent review checked scorer thresholds and boundaries, cell bindings, the calibration data, and the byte comparison. The 64 registered trials remain for the orchestrator.

## Pre-run deviations (decided by independent reviewer, 2026-12-10)

> Use eight matched development seeds 61042001–61042008 in every arm. Count 2 s from restored state and stimulus onset. Before scoring outputs, require each RRN cell independently to total 75–119 spikes inclusive across the eight 6 Hz/no-smell trials (4.6875–7.4375 Hz), and 0–7 spikes across the eight off/no-smell trials (<0.5 Hz). Otherwise return INVALID. Retain the original three-seed calibration and its missed ±10% criterion as an engineering observation. Assess isolated rate accuracy with the existing 400 × 2 s synthetic test per dose.

> Require nonnegative integer ORN and DM1/VA2 spike counts on both sides in every trial. At each dose and on each side, compare DM1/VA2 counts for both-smell minus no-smell by matched seed. Require a positive difference in at least 7/8 pairs and a mean difference greater than its sample SD. Report n, mean and sample SD. Missing or failed input yields INVALID before P1/P2. A passing off-arm smell contrast alongside a failed P2 counts against preserved modulation. Abolition would require a direct interaction test.

## SHA-256 pins

Hashes cover the raw bytes on disk. The plan hash includes the blank line before this heading.

- `d9614b2f87dedd507c0c8987fdf4b550ba0c9c302d1438e41c8ae353ed2b0985`  `docs/tracks/rrn-rest-PLAN.md (bytes before the SHA-256 pins heading)`
- `7f6219793c87837df2a0e182a2930b845720fcf5929d939203819f2e468bc3dc`  `runs/rrn-rest/run.py`
- `7bdc013a2e05caa3675eeef7361c891d5fda6b9b379e2785e919adfe60668d5b`  `runs/rrn-rest/score.py`
- `91b7d3411770aed1d23c7234216ecd8de83eef33e818dd2747403d47cae36efc`  `runs/rrn-rest/queue.sh`
- `2fff40cf2633be3229248d1192c1f0f1067e51141b35a0da1d5e674ecfea1a87`  `src/fly_reembodiment/brain/fast.py`
- `950a93e027e2ae7e08c601b527259ac5cea975081ab44f3316598c2625018bbc`  `src/fly_reembodiment/foraging.py`
- `214c42ee0a5f963bc2e266ce0694a45beedfe7e8b3a45243bae409181f69361a`  `src/fly_reembodiment/parts.py`

## Result (2026-12-10 04:00 PT; independent review 03:58 (helper AA, Astra 6.2 high): FAIL correct, all numbers recomputed, wording fix applied)

Run 2026-12-10 03:35-03:55, `bash runs/rrn-rest/queue.sh`, 64/64 trials, frozen scorer -> runs/rrn-rest/results/score.json.

All summaries use eight matched development seeds and report mean ± sample SD. Both input checks passed. At 6 Hz without smell, left and right Roadrunner cells produced 91 and 94 spikes in total (5.69 ± 2.28 and 5.88 ± 1.46 Hz). Both totals were zero with resting firing off. At every dose, bilateral smell increased pooled DM1/VA2 **receptor-neuron** counts in 8/8 pairs on each side, by 4,988 ± 72 spikes left and 5,770 ± 54 right.

**Registered verdict: FAIL.** Without smell, 6 Hz resting input raised the four-cell walking-command rate by 4.36 ± 1.20 Hz (8/8 positive, P1 passes). At 6 Hz, the paired smell difference averaged −1.34 ± 1.80 Hz (2/8 positive, P2 fails). With resting input off, smell raised the rate by 2.58 ± 1.02 Hz (8/8 positive). This meets the registered condition counting against preserved modulation. The negative mean was smaller in magnitude than its paired SD. The assay established neither reliable suppression nor abolition of the smell response by resting firing. The latter would require a direct interaction test.

Across resting inputs of 0, 2, 6 and 10 Hz, the four-cell means rose monotonically without smell (0.20 ± 0.26, 2.30 ± 0.81, 4.56 ± 1.01, 6.67 ± 0.97 Hz) and with smell (2.78 ± 0.96, 3.17 ± 1.10, 3.22 ± 1.39, 3.81 ± 1.65 Hz). Per-cell, per-side summaries are in `score.json`.

With the hand-set 25 Hz decoder span, mean actuator requests were 0.014 ± 0.017 (off, no smell), 0.108 ± 0.014 (6 Hz, no smell) and 0.093 ± 0.027 (6 Hz, smell). The leg-loop body calibration gives 0.70 mm/s at a fixed request of 0.10. A time-averaged request on this nonlinear curve cannot establish walking speed. The held-still assay measured neither movement nor steering. It applied a female-measured resting rate to a male model. Natural DNg100/DNg97 rates, the circuit mechanism and generalization to real flies or held-out seeds remain unresolved.
