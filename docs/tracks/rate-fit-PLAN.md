# Fitted rate model: held-still side test PLAN (2026-12-11, D-FLY-12 A)

Owner, 2026-12-11: "A, install GPU library" (approach A of docs/tracks/new-approach-PROPOSAL.md).
Written before any fit is run. Anything changed after seeing results is labelled DEVIATION.

## Question
When the MaleCNS wiring runs as a rate model whose per-cell-type numbers are fitted ONLY to antennal-lobe
recordings and resting rates, does smell on one antenna raise the turn cell (DNa02) on the same side, and does
the side flip when the stimulus is mirrored? (Real flies: yes, Rayshubskiy et al. 2025, held out here.)

## Model (src/fly_reembodiment/brain/ratemodel.py)
- Wiring: MaleCNS v1.0, signed synapse counts (acetylcholine +, GABA/glutamate/histamine -), with the
  owner-approved mirrored left smell cells (D-FLY-11 A, `mirror_left_orns`). 166,700+ cells.
- tau dv/dt = -v + bias[type] + gain[type] * scale * (W r) + I; r = clamp(v, 0, 200 Hz); tau 20 ms, dt 5 ms.
- Unknowns: gain and bias per cell type, shared by left and right copies (untyped cells get their own), one
  global scale. Smell cells (ORNs) are inputs: their rates are set directly, not simulated.
- Each condition runs 0.4 s from rest; the score is the mean rate over the last 0.1 s.

## Fit targets (the only data the optimizer sees)
1. Olsen et al. 2010 ORN->PN transform, baseline-subtracted: PN = Rmax x^1.5 / (x^1.5 + sigma^1.5 + s^1.5),
   x = evoked rate added to that glomerulus's ORNs on BOTH antennae. DM1 144/44.8, DM4 170/16.3, DL5 167/11.8,
   VM7d 163/12.4 (Rmax Hz / sigma Hz); x = 10, 30, 100 Hz, s = 0 (private odor). Lateral suppression: DM4
   x = 30 Hz plus every other ORN type +20 Hz, s = (10.63/190) * sum over the 51 types of evoked rates.
2. Gaudry et al. 2013: one antenna's DM1 ORNs +30 and +100 Hz -> same-side / other-side DM1 PN = 1.86;
   DM6 ORNs +30 and +100 Hz -> 1.47. Both antennae, each side in turn (8 conditions).
3. Resting rates with ORNs at spontaneous rates (de Bruyne 2001 where known, else 8 Hz): uniglomerular PNs
   (ALPN types named <glomerulus>_..PN) 1-10 Hz; antennal-lobe local neurons (class ALLN) mean 2-8 Hz.
4. Generic limit (not a recording): any cell above 100 Hz in any condition is penalised.
5. Regularisation: gains and biases pulled toward 1 and 0.
No DNa02, DNa01 or lateral-horn data is used in fitting.

## Replicates
5 independent fits (seeds 0-4: random 5% jitter of starting gains, same targets). Each fit runs a fixed
600 optimizer steps (Adam, lr 0.03). Fit quality per target is reported for every replicate.

## Held-out test (after fitting; fitted numbers frozen)
Fictive odor as in Rayshubskiy 2025 (Orco>CsChrimson, 500 ms, one antenna): every ORN on one antenna
+A Hz above spontaneous. Arms: LEFT antenna, RIGHT antenna (mirror), BOTH, NONE (control). Primary A = 30 Hz;
A = 10 and 60 Hz reported as secondary. Input check: per-side summed ORN rate in each arm.
Measure: change in DNa02 rate (left cell, right cell) vs the NONE arm, mean over the last 0.1 s of 0.4 s.
Pass for one replicate: in LEFT, dL >= +3 Hz and dL - dR >= 3 Hz; and in RIGHT, dR >= +3 Hz and
dR - dL >= 3 Hz (real immobile flies: ipsilateral about +14 Hz, contralateral about +3 Hz).
Overall PASS: at least 4 of 5 replicates pass at A = 30 Hz.
Counts against the idea: ipsilateral not larger than contralateral in either mirrored arm, or both turn cells
moving together.
Reported, not scored: DNa01 (real: same direction, weaker), BOTH arm, rest rates of DNa02 (real immobile
~5 Hz).

## What this cannot show
- Timing (real turn cell leads the turn by ~150 ms) and anything about walking or finding food.
- Whether the fitted numbers are the real ones: several settings may fit equally well.
- Fictive-odor strength at the antenna is unknown; 30 Hz is a chosen value, hence the 10/60 Hz report.
- Rate model, not spikes: no spike timing or spiking noise.

## Result (2026-12-11 17:45; NOT yet independently reviewed)
**Verdict under the frozen rule: FAIL** (0 of 5 replicates pass at A = 30; 0 of 5 at A = 10 and 60).
Direction is right in every replicate, size is about 100x too small. Files: runs/rate-fit/results/seed0-4.json,
score.json. All 5 fits finished (queue log ALL DONE 17:45, no errors).

| Held-out, change in DNa02 vs NONE (Hz), mean +- sd over 5 fits | left cell | right cell |
|---|---:|---:|
| LEFT antenna +30 Hz | +0.12 +- 0.01 | -0.03 +- 0.01 |
| RIGHT antenna +30 Hz | -0.04 +- 0.00 | +0.11 +- 0.00 |
| LEFT +60 | +0.36 +- 0.02 | -0.09 +- 0.00 |
| RIGHT +60 | -0.08 +- 0.00 | +0.34 +- 0.02 |
| Real immobile fly (Rayshubskiy Fig. 6D) | ipsi about +14 | contra about +3 (early trough) |

- Input check: resting summed ORN rate left 10,487 / right 10,358 Hz; LEFT 30 raises only the left sum (51,197).
- Same-side rise and mirror flip hold in all 5 replicates, with spread 10x smaller than the effect, but the
  rise is 0.1 Hz against a 3 Hz pass line. Resting DNa02 0.22-0.24 Hz (real immobile about 5 Hz).
- Fit quality (seed 0, others similar): total loss 0.27-0.29. Olsen at x = 30: DM1 41 vs 51 target,
  DM4 80/69 vs 121, DL5 30 vs 134 (poor), VM7d 142/129 vs 129. Gaudry DM1 ratio 1.4-1.6 vs 1.86.
  LN rest 3.1-3.4 Hz (target band 2-8).
- Observation, not a test (runs/rate-fit/diag/attenuation.json, seed 0): 94% of all cells rest below 0.5 Hz
  (median 0.004 Hz). The odor change is large in the antennal lobe (PNs mean |change| 3.2 Hz, LNs 8.8 Hz) and
  shrinks to 0.15 Hz in Kenyon cells, 0.09 Hz in MBONs and about 0.01 Hz in other central cells. 97% of
  DNa02-left's 1,112 input cells are below 0.5 Hz at rest (one seed; PN/LN values are the left side). Where
  and why the response weakens was not located (review V, 2026-12-11). Resting DNa02 0.19-0.24 Hz across
  both cells and 5 fits.

## Deviations (before the 5 fits were run)
- DEVIATION 1 (starting strength, not in the plan): chosen by fit loss only. Smoke fits of 60 steps from
  starting scale 0.003 (seed 99) and 0.001 (seed 98) ended at total fit loss 0.74 and 0.62; 0.001 is used.
- DEVIATION 2 (held-out data seen during setup): a 3-step smoke fit (seed 99, scale 0.001) printed its
  held-out fictive-odor numbers before the script was changed to save them only to file. They were not used
  for any choice; the starting-strength choice above used fit loss only. Smoke seeds 98/99 are not counted.

## Independent review (Astra, review V, 2026-12-11 20:05) and fixes
FAIL stands (0/5 at 10, 30, 60 Hz; numbers reproduce from checkpoints). Corrections applied above: no cause is
claimed for the weak response. Noted, not rerun: (1) the Olsen suppression target used 53 ORN types (40.3 Hz)
where the plan said 51 (41.8 Hz); (2) the Gaudry loss fits (ipsi+1)/(contra+1) with the other antenna at rest,
not Gaudry's through-origin slope with that antenna removed; (3) the held-out stimulus drives every sided ORN,
including 97 left / 96 right maxillary-palp ORNs, while the real study lit one antenna; (4) scores round rates
before subtracting (verdicts unchanged at full precision).
