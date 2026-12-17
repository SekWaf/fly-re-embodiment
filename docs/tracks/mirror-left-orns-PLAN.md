# Mirror the right antenna's surplus smell cells onto the left (D-FLY-11 A) - PLAN

Owner 2026-12-10 16:10: "A: mirror right cells" (D-FLY-11). Background: docs/tracks/smell-sides-audit.md (male map
883 left / 1,343 right sided smell receptor cells; right feeds 41% more vinegar-weighted connections; female balanced).
Per owner 2026-12-10, no pre-run review; one independent check at the end.

## Question
With mirrored copies of the right antenna's surplus smell cells added to the left, (1) do the two antennae drive the
brain as mirror images when smell is held on one antenna (fly held still), and (2) does the walking fly then steer
toward food?

## Build (off by default: config `malecns_mirror_left_orns`, default false)
- `malecns.mirror_left_orns(table, pre, post, counts)`: for every `ORN_*` type with sided counts nR > nL, copy
  k = nR - nL right cells to the left. Choice of cells (deterministic, representative): sort that type's right cells by
  total output synapses (ascending, ties by bodyId) and take ranks round((i + 0.5) * nR / k - 0.5), i = 0..k-1.
  Types with nL >= nR are left unchanged. The 409 side-unknown cells are unchanged.
- Each copy: id MIRROR_ID_OFFSET + original id; side / rootSide L; inputs and outputs of the original with every
  partner replaced by its contralateral counterparts (`_counterparts`: same group, else same type, else kept),
  synapses split evenly (same rule as the approved CB0683 mirror); a partner that is itself copied maps to its copy.
- The extended table must reach everything that selects smell cells by side: OrnSense (odor + 8 Hz rest), hunger
  smell gains, ORN depression, resting firing, and the per-side spike counters. Copies count as left.
- Report per type: nL before/after, nR, synapses added, synapses whose partner was kept on the same side.
- Unit tests: off = byte-identical model; on = per type sided counts equal where nR > nL; copies driven by left odor.

## Stage 1: held still (input symmetry)
- Settings: the walking test's brain settings (Roadrunner rest 6 Hz, hunger, measured smell), body held still, legs
  not fed, no wind. Smell held at 0.01 (about the arena level at the antennae) on: left antenna only, right only, none.
- Arms: mirror off / on. Seeds 61046001-61046006 (6 matched), 2 s each, first 0.5 s discarded. 36 runs.
- Input check (rule 4): smell-cell spikes per side rise only on the smelled side, in both arms.
- Measures, per run, from the vinegar-responsive projection neurons (uniglomerular PNs of the 12 strongest vinegar
  types, as in the audit): PN_L and PN_R spikes. Ipsilateral advantage I_left = (PN_L - PN_R | left only),
  I_right = (PN_R - PN_L | right only), each minus the no-smell value. Asymmetry A = (I_right - I_left) / (I_right + I_left).
  Also turn cells DNa02 L - R under left-only vs right-only (descriptive; standing turn cells are near silent).
- Pass: mirror on |A| <= 0.2 (mean over seeds) AND |A_on| < |A_off| by more than the SD of the paired differences.
- Against the idea: |A_on| > 0.2 or no reduction from off.
- Stage 2 runs only if Stage 1 passes.

## Stage 2: walking food test (mirror on)
- Exactly the speed-anchor Stage C (docs/tracks/speed-anchor-walk-PLAN.md): arms active / blind / no_yaw, seeds
  24208-24211, food left / right / ahead / behind at 12 mm, 8 s, 48 trials, anchor.json unchanged, same frozen pass
  rules and gates. Only factor changed: `malecns_mirror_left_orns` true. The existing 2026-12-10 FAIL run is the
  matched mirror-off arm.
- Measures and pass rules: as that plan (yaw sign swaps with food side beyond SD; progress active - blind and
  active - no_yaw beyond SD of differences). Descriptive: smell-cell spikes per side, speed, DNa02, mouth on sugar
  with feeding command.

## What it cannot show
Development seeds only; no held-out test. Wind carries the odor toward -y in this arena, so left and right layouts
are not mirror images for the plume (same in both arms). The copies are real right-side cells mirrored, not the
fly's actual missing left cells. A pass does not show the fly finds food in general.

## Amendment before any run (2026-12-10 16:20, after builder AK found a blocker; no results seen)
runs/speed-anchor walk.py / score.py refuse any change to the model source fingerprint (malecns.py, foraging.py,
orn.py), so Stage 2 cannot reuse them unchanged. Instead: copy them into runs/mirror-left-orns/ with the fingerprint
check replaced by (a) anchor.json SHA-256 must equal the frozen 798065c5... and its numbers are used unchanged, and
(b) an equivalence gate: with `malecns_mirror_left_orns` false, the new code re-runs trial active-24208-left for the
first 1.0 s and every trace row must equal the saved mirror-off trace (runs/speed-anchor/results/walk) exactly.
If (b) fails, stop. Everything else in Stage 2 (arms, seeds, rules, gates, scorer logic) is unchanged.

## Result (2026-12-10, Stage 1; independent review (helper AL, Astra 6.2 high))

**Stage 1 failed the frozen improvement rule.** All values are mean ± sample SD across the same six matched development seeds. Spike counts cover 1.5 seconds.

Input reached the intended antenna. For left/right odor respectively, receptor spikes above no-smell baseline on the stimulated side were 4,509 ± 51 / 5,551 ± 47 with mirroring off and 5,692 ± 47 / 5,586 ± 50 with it on. Opposite-side changes were −7 ± 7 / −3 ± 3 off and −10 ± 1 / −4 ± 2 on.

| Mirror | Odor | Left PN spikes | Right PN spikes | Total |
|---|---|---:|---:|---:|
| Off | None | 0.2 ± 0.4 | 0 ± 0 | 0.2 ± 0.4 |
| Off | Left | 19.7 ± 2.4 | 3.5 ± 1.6 | 23.2 ± 4.0 |
| Off | Right | 31.7 ± 6.9 | 51.8 ± 2.6 | 83.5 ± 7.7 |
| On | None | 0 ± 0 | 0 ± 0 | 0 ± 0 |
| On | Left | 28.0 ± 4.1 | 6.7 ± 2.1 | 34.7 ± 4.9 |
| On | Right | 34.2 ± 6.3 | 60.0 ± 6.4 | 94.2 ± 11.8 |

| Mirror | I_left | I_right | A | Absolute A |
|---|---:|---:|---:|---:|
| Off | 16.0 ± 1.3 | 20.3 ± 6.8 | 0.094 ± 0.176 | 0.155 ± 0.114 |
| On | 21.3 ± 4.3 | 25.8 ± 4.6 | 0.096 ± 0.143 | 0.129 ± 0.107 |

Both arms met the 0.2 limit. The paired reduction, **0.026 ± 0.100**, fell below the required one SD. PN counts resolved the side swap and the larger total response to right odor, but could not resolve this small improvement. With mirroring on, same-side PNs contributed 32.0 ± 3.1 extra spikes to the right-odor excess and opposite-side PNs contributed 27.5 ± 7.1.

DNa02 left-minus-right counts under left/right odor were 1.0 ± 1.5 / 1.0 ± 2.1 off and 4.7 ± 7.2 / 2.5 ± 3.1 on, without a clear reversal. Walking, food finding and held-out seeds remain untested.

Picture: docs/results/2026-12-10-mirrored-left-smell-cells.png (scripts/mirror_left_orns_png.py). Build check and scores: runs/orchestra/r6/answer-AL-mirrorresult.md. Stage 2 not run (gated on Stage 1). Mirror stays off by default.
