# Weak-smell left lean and the lateral-horn exchange

## Question and prior observations

Does the asymmetry in ipsilateral LHCENT2 inhibition of LHPD2a1 drive the weak equal-smell DNa02 left lean in the held-still MaleCNS model?

Recomputed from `runs/sensor-fix/N1/{trials.json,all_counts.npz}` with the pinned MaleCNS cell IDs, at 0.044 for 2 s, seeds 89–104 (n=16 matched seeds). These observations nominate the pathway. Values are mean ± sample SD in spikes per 2 s.

| Readout | Left | Right |
| --- | ---: | ---: |
| LHPD2a1 bilateral interaction | 54.75 ± 12.11 | 5.50 ± 2.22 |
| DNa02 bilateral interaction | 2.75 ± 2.52 | −0.0625 ± 0.93 |
| DNa02 with equal smell | 3.625 ± 2.00 | 0.3125 ± 0.60 |

DNa02 left minus right with equal smell is +3.3125 ± 1.89 SD (SE 0.472, versus the prior summary's 0.48). With left-only and right-only smell the leans are +0.875 ± 1.36 and −0.375 ± 0.62. The paired mirrored contrast is +1.25 ± 1.39. This weak-level history motivates the prospective unilateral gate.

## Pinned anatomy and diagnostic edits

Verified from MaleCNS v1.0 annotations, transmitter consensus and connection-weight Feather files in the manifest's dataset. N1's saved IDs verify the side assignments used for the readouts. The table gives one presynaptic row per target ID, in target order. The model multiplies signed counts by 0.275 mV per synapse before other configuration edits. The run checks the effective native weights against these values.

| Side | DNa02 | LHPD2a1 target IDs | LHCENT2 source (GABA) and counts | DM1_lPN source (ACh), direct counts and LHCENT2 count |
| --- | --- | --- | --- | --- |
| Left | 523769 | 24969, 48739, 518919, 520759 | 519692. 61, 49, 51, 20 (181 total, −49.775 mV) | 10208. 132, 83, 90, 56 (361 total, +99.275 mV). To LHCENT2, 90 (+24.75 mV). |
| Right | 10360 | 25229, 31297, 33779, 43179, 53321 | 11341. 92, 70, 51, 24, 61 (298 total, −81.950 mV) | 10176. 101, 36, 32, 18, 48 (235 total, +64.625 mV). To LHCENT2, 175 (+48.125 mV). |

LHCENT2 is paired by annotation group 11341. The nine LHPD2a1 cells include group 24969 (1 L, 1 R), group 31297 (3 L, 2 R), and two ungrouped right cells. The exchange is defined at the level of the homologous **ipsilateral type-to-type projection**. It preserves all existing partners and each side's relative edge strengths. A cell-by-cell exchange would require additional identity assumptions.

- **Native** uses the current default, including mirrored right CB0683 and the humidity/heat sensor fix.
- **Exchange** multiplies the four left inhibitory magnitudes by 298/181 and the five right magnitudes by 181/298. The side totals become 298 and 181 synapse equivalents.
- **Sham** transfers 58.5 synapse equivalents on each side from that side's strongest row to the remaining rows in equal shares. Ties use the lowest target ID. Left magnitudes become 2.5, 68.5, 70.5, 39.5. Right magnitudes become 33.5, 84.625, 65.625, 38.625, 75.625. Side totals stay 181 and 298.
- Both edits change four left and five right weights. Each has a sum of absolute changes of 117 synapse equivalents (32.175 mV) per side, 234 (64.35 mV) overall. All nine signs remain inhibitory. DM1 and every other pathway use native weights.

## Trial design

Run the existing held-still assay with `runs/hungry-pilot/active-24001/manifest.json`, concentration 0.044, 2.0 s per trial, reserved seeds 113–120 (n=8 matched seeds), three wiring conditions, and `--save-all`. Each condition uses the same file, brain defaults, seed order, stimulus order and trial count. There are 96 planned trials plus the assay's built-in identical-count replay of the first trial per condition, used only for determinism. Treat each diagnostic versus native as a single wiring factor.

| Arm, in run order | Left antenna | Right antenna |
| --- | ---: | ---: |
| none (factor-off) | 0 | 0 |
| left | 0.044 | 0 |
| right (mirrored unilateral) | 0 | 0.044 |
| both | 0.044 | 0.044 |

The inputs go directly to the antennae. The fixed assay has no body, heading or target coordinates, so the arena layout balance rule has no spatial layouts to balance here. Left and right direct stimulation are equally represented on every seed. Record all spikes and score L/R DNa02, L/R LHPD2a1 and the side-labeled ORN counts pooled using the assay's receptor definition.

One optional engineering smoke uses exchange, seed 89, both, 0.2 s. It checks execution and prints its single row. It skips replay to stay within the one-trial limit. Its row is excluded from all summaries, the scorer and any interpretation of held-out results. The fixed design and rules stand regardless of that row.

## Scoring fixed before simulation

Require all 96 saved rows, identical replicate checks, and matching neuron order and wiring records across conditions. Report mean, sample SD (ddof=1) and n for each seed-based readout, including paired contrasts. A claim needs an independent agent's review of this plan and the final results.

1. **Input gate.** Before reading neural outputs, require each edited ORN count to be within 2% of the native count on the same seed, arm and side. Native zero must match zero. In each condition and each stimulated arm, require the stimulated side's fractional ORN increase from air to be positive and exceed its sample SD. For unilateral arms, the same-side fractional increase minus the opposite-side fractional increase must also be positive and exceed its own sample SD. Fractional changes use each side's own matched air count. This tests receipt and mirroring despite unequal receptor populations.
2. **Primary readouts.** Compute DNa02 lean as `both_L - both_R`. Compute the LHPD2a1 interaction separately per side as `both - left - right + none`, then take the left-minus-right interaction. For each readout, an exchange reversal requires native mean > 0 and exchange mean < 0, with the magnitude of the mean paired change greater than the sample SD of that change and the sample SD of each condition. Apply the same reversal definition to sham versus native.
3. **Direction and activity controls.** In every condition require mean left-only DNa02 lean > 0 and mean right-only lean < 0. The mean matched contrast (left-only lean minus right-only lean) must exceed its own SD. Require the bilateral DNa02 pooled mean total in each edited condition to be at least 50% of native, with a positive native total. Report paired per-seed values of edited total minus half native total.
4. **Decision.** Input failure makes the run invalid for output interpretation. A qualified sham reversal on either primary readout, a total below the threshold, or lost or unresolved unilateral direction counts against a selective exchange interpretation. With valid controls, reversal of both exchange readouts passes. If only LHPD2a1 reverses, report “look downstream”. All other patterns fail the planned reversal prediction. Record any deviation after inspecting results.

## Limits

This assay can show sensitivity to the projection strength in this model at one concentration. It cannot isolate individual LHPD2a1 target cells or the first source of lateral asymmetry, exclude contributions from direct DM1 excitation or downstream nonlinearities, establish walking behavior, or establish the fly's real wiring or behavior. The sham matches edit size, row count and side totals, while testing one particular redistribution. Any later repair requires an independently verified missing or under-traced cell under the owner's mirror rule.

## Amendment 1 (orchestrator, 2026-12-07 01:45 PT, before any full run)
Rule 3's unilateral direction control is changed before running: at the weak level native's own mirrored contrast
(+1.25 +/- 1.39 SD on seeds 89-104) is within its spread, so an absolute requirement would fail every condition
regardless of the exchange. "Direction preserved" now means: in each edited condition, the per-seed paired change in
the mirrored contrast (left-only lean minus right-only lean) versus native has mean >= minus its sample SD. Whether
each condition resolves the direction on its own (the original rule) is still reported, as
`DNa02_native_direction_resolved`, descriptively. Native is the reference for this control. The run order also
changes: both queues share the PC's two brain slots with docs/tracks/arena-replay-PLAN.md.
Note (reviewer): with native's weak-level contrast inside its spread, the amended direction control is lenient; a
"pass" is reported with that caveat. Seeds 113-120 are development seeds, not the final held-out seeds (24100-24111).


## Result (2026-12-07 03:30 PT; seeds 113-120, n=8 per condition, replicate checks identical)
Deviation: the queue's final log check used an exact-line match that the Windows line endings defeated, so it
stopped before scoring; the three logs do end with "replicate identical: True" and the scorer was run by hand
(`PYTHONPATH=src:scripts .venv/Scripts/python.exe scripts/lh_exchange_score.py runs/lh-exchange`).
Input gate valid. Pre-set decision: **failed reversal prediction** (no failed controls).
| condition | equal-smell DNa02 lean (both minus none), mean +/- SE (SD) | LHPD2a1 interaction L-R, mean (SD) | DNa02 total both |
|---|---|---|---|
| native | +1.50 +/- 1.39 (3.93) | +53.3 (15.7) | 7.1 |
| exchange | -0.25 +/- 1.40 (3.96) | +4.4 (6.3) | 6.1 |
| sham | -0.12 +/- 1.59 (4.49) | +19.1 (5.4) | 5.8 |
Reading (pending independent review): on these 8 seeds the native weak-smell lean itself is not distinguishable
from zero (+1.5 +/- 1.4), so no edit could show a reversal. The exchange removes most of the left/right lateral-horn
interaction difference, but the size-matched sham removes much of it too and lowers the DNa02 lean by the same
amount (-1.6 vs -1.75, both within their SD), so this test gives no evidence that the LHCENT2 -> LHPD2a1 difference
drives the weak-smell lean. Earlier N1 (+3.3 +/- 0.5, seeds 89-104, n=16) and these seeds disagree in size: the
weak-level lean is small and noisy relative to n=8.
Cannot show: the cause of the weak-level lean; whether a larger n would show one; walking behaviour.
Independent review (rule 9): all numbers reproduced, no scorer bugs found. Corrections: the pre-set label "failed
reversal prediction" is better read as **not interpretable** — native's lean was only ~1.1 SE from zero, so there was
nothing to reverse. At the lateral-horn level the exchange removed 92% of the left/right interaction difference vs the
sham's 64% (difference ~1.5 SD), so the exchange was the stronger edit there; DNa02 changes were equal (exchange
-1.75, sham -1.62, difference -0.12 SD 2.36). Inconclusive; not evidence against the pathway either. (score.json's
"lean" is both-arm L-R without subtracting "none": native +2.12, exchange +0.38, sham +0.50.)

