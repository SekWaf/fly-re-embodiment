# Do the legs' own sensors raise the turn cells toward their walking rate? Held still, leg movement replayed (PLAN)

Drafted 2026-12-08 20:05 PT, before any scored trial; review fixes 1-6 applied 20:10 PT (runs/orchestra/r6/answer-H-planreview.md). Owner decision D-FLY-7 A (2026-12-08 15:45): "add leg touch and
leg position sensing; borrow missing scale, labelled". Exploratory first test of a new, off-by-default input
(`leg_mechanosensation`). Walking mode (hand-set DNa02 drive) is OFF in every arm: the owner's rule makes it cheating.

## Why
In a real walking fly the turn cells DNa02 fire about 20 spikes/s (about 1.3 when quiet; five female recordings,
docs/tracks/dna02-measured-rates.md). In our model they sit near silence. In 12 archived seeds with odour 0.044 and the artificial DNa02 drive, cells averaging below
0.5 Hz supplied 87% of direct excitatory weight onto DNa02 (runs/orchestra/r6/answer-B-inputs.md). AN03A008 (front-leg touch
bristles SNta29, cord interneurons) was the strongest direct excitatory type on each side; AN04B003 (middle/hind-leg hook
movement sensors SNpp39/41, cord interneurons) was another major input. This observation motivates testing leg feedback. The model contains those sensors, but the simulated legs never
feed them. Literature (runs/orchestra/r6/answer-A-source-full.md, advisor-review.md): the real source of the steady
walking rate is not settled; leg feedback is a legitimate candidate, its share unknown.

## Input (encoder; numbers from runs/orchestra/r6/answer-E-legcurves.md)
Legs assigned by `rootSide` (L/R) and `entryNerve` (ProLN/ProAN/VProN/DProN front, MesoLN middle, MetaLN hind).
Femur-tibia (FeTi) included angle a (deg, up = extension), its rate v (deg/s), from the simulated legs.
- Hook (SNpp39 = extension, SNpp41 = flexion; split by wiring inference, UNVERIFIED): 50 Hz while s*v > 50 deg/s, else
  0. Threshold BORROWED (Dallmann et al. 2025 calcium fit); 0 / 50 Hz BORROWED (locust FeCO units).
- Claw (SNpp50, SNpp51): 40 Hz x normalized position curve (Mamiya et al. 2018 Fig. 5D, MEASURED shape, flexion- /
  extension-preferring by type, last movement direction held); 0 / 40 Hz BORROWED (locust tonic FeCO).
- Club (SNpp40, 47, 56, 57, 60): 21 Hz while |v| > 50 deg/s; BORROWED (stick insect; Dallmann threshold).
- Touch (front-leg SNta29 only in this test): on each front tarsus ground-contact onset, the MEASURED 50-ms bin train
  280, 60, 40, 20, 40, 20, 20, 20, 20, 20 Hz, stopped at lift-off (Tuthill & Wilson 2016, one femur bristle;
  bristle location on the leg UNVERIFIED; rest 0 BORROWED).
- Not driven in this test: hair plates, campaniform sensilla, other/unresolved types, taste (no curve or no location).
Rates merge with other senses by max per cell, applied per 20 ms window (the existing coupling setting, answer-F).
Provenance (review fix 2): the hook threshold and 0/50 Hz, claw 0/40 Hz, and club threshold and 0/21 Hz are BORROWED;
the claw shape is MEASURED normalized calcium. Digitized curves, direction initialization and subtype assignments are
frozen before scoring; assignments lacking support are omitted. All ten 50-ms bristle bins are MEASURED in one femur
bristle (no population spread) and BORROWED for SNta29, including rest 0 and peak 280 Hz; tarsal contact as local bristle
deflection is UNVERIFIED, so touch arms are exploratory. Bin rates are averaged over elapsed bin time within each 20 ms
window. All scales frozen. Only mapped receptors are driven; zero artificial relay or DNa02 drive.

## Leg traces (body only, no brain; scripts/capture_leg_trace.py, runs/leg-trace/)
Captured 2026-12-08 19:53 (runs/orchestra/r6/answer-G-capture.md, seed 0, 1 ms samples, 0.5 s settling discarded):
stand (2 s; legs static on the ground, thorax excursion 5e-10 mm, all legs 100% contact), straight (L/R drive 1.0/1.0),
left (0.3/1.0), right (1.0/0.3), 3 s each. Stand is static, so its 3 s replay repeats one constant sample (identical to a
3 s capture; review fix 3 noted). Replay uses the same 3 s window in every seed. Traces are body data, not tuned.
Unilateral replays (review fix 3, the mirror arms for rule 2): left_only = the three LEFT legs' channels from straight,
the three right legs' channels from stand; right_only = every homologous leg sample exchanged (left<->right), including
standing channels, contact history and encoder initial state. The independently captured turns are descriptive only.
The body is held still with no target, so target layouts (rule 5) do not apply.

## Fixed settings
Male map defaults (24 h hunger, measured resting smell-cell firing 8 Hz, smell-sensor and humidity rules on), held
still, odour 0 (no food smell), wind off, NO DNa02 drive, 3 s per trial, measured decoder. Seeds 169-180 (new; none
used before). 2 workers, staggered 2 min; free RAM >= 16 GB; one repeat per worker must be identical.

## Arms per seed (9)
off (encoder off) | stand | straight (bilateral) | left_only | right_only | straight_hook_claw_club (no touch) |
straight_touch (touch only, exploratory) | left_turn | right_turn (descriptive). One factor per comparison: leg input vs
off; movement vs stand; left-only vs its exact mirror (rule 2); parts vs whole.

## Measures
Per arm: DNa02 left / right rate (Hz), mean (L+R)/2 and L-R; AN04B003 and AN03A008 rates per side; afferent spikes
per class per side (rule 4); yaw (deg/s, + left) from the measured decoder. "Beyond SD" = |mean of per-seed
differences| > SD of those differences; directional claims need >= 9/12 same sign. n, mean, SD, SE reported.

## Input checks (rule 4; review fix 4; any failure makes its downstream contrast "not readable")
(a) Before inspecting downstream spikes, the scorer independently computes expected Hz per body ID and window from
anatomical side, geometric FeTi angle, signed speed and contact transitions (own code, not importing the encoder), and
checks extension, flexion, hold, onset and release on each side. Required: agreement with the encoder to rounding, zero
encoder contribution to excluded IDs, and exact exchange of mirrored stimulus channels between left_only and right_only.
(b) Actual afferent spikes per cell are reported by subtype and side. In each unilateral arm, each recruited class
fires more on the stimulated side than in stand, beyond paired SD with >= 9/12 positive pairs.
(c) off arm: zero leg-encoder input. (d) Repeats identical (one per worker). (e) Trace mirror check from the capture.

## Predictions (review fix 5; exploratory criteria)
P1 (leg sense supplies walking firing): passes if straight minus off mean DNa02 (L+R)/2 exceeds paired SD, >= 9/12
differences are positive, and straight averages >= 5 Hz. Any missed condition fails. 5 Hz is a partial-response
threshold; the real-fly ~20 Hz is a benchmark only. An increase is attributed specifically to movement only if straight
minus stand also exceeds paired SD with >= 9/12 positive.
P2 (balance): straight |L-R| vs off |L-R|, reported descriptively.
P3 (mirror, rule 2): DNa02 L-R has opposite signs in left_only and right_only with consistent orientation in >= 9/12
matched pairs, and the absolute mean paired contrast (left_only L-R minus right_only L-R) exceeds paired SD. Otherwise
P3 fails. Its sign is reported descriptively.
Descriptive: parts (hook/claw/club vs touch); AN04B003/AN03A008 firing; yaw; turns. n, mean, SD, SE across seeds.
Any change after seeing results is labelled a deviation.

## Execution (review fix 6)
3 s x 12 matched exploratory seeds screens for a large acute effect on these traces; power for sparse firing,
sustained effects and other gaits is unknown. Seeds 181-192 stay untouched for a final test. Free RAM >= 18 GB before
each worker starts. An independent reviewer checks plan, deviations and results before any success or causal claim.

## Cannot show
Whether the real fly's walking firing comes from leg feedback (only that our model's wiring can carry it); closed-loop
effects (legs respond to brain orders; replay is open loop); front-leg hook suppression during active walking (not
modelled); the correctness of borrowed scales (a different scale could change P1); hair plates, campaniform sensilla
and unresolved sensors (not driven); smell or wind interaction (both off here).

## Plan review (2026-12-08 20:00 PT, independent agent Astra 6.2 high, before any run)
Verdict on the first draft: don't run. Six fixes (rationale wording, provenance, unilateral mirror arms built from the
straight trace, an independent encoder-input gate, exact pass rules, execution limits) applied above. Optional note kept:
odour 0 and wind off isolate leg input; the result applies to this odour context only.

## Pre-run notes (2026-12-08 20:20 PT, before any scored trial)
Implementation (builder report runs/orchestra/r6/answer-I-build.md): replay reads one trace sample at the start of each 20 ms window, so contact
edges shorter than a window can be missed and a foot already planted at the first sample has no onset; claws with no prior
movement direction use the mean of their two branches; stand repeats the first capture sample with zero velocity. The
scorer's independent expected-Hz gate uses the same sampling. Smoke (seed 169, straight, 0.2 s) is engineering only.

## Result (2026-12-08 21:10 PT; frozen scorer runs/leg-senses/score.json; independent review runs/orchestra/r6/answer-J-resultreview.md re-scored from the saved rows: numbers stand)
Input checks: repeats identical (both workers); encoder matched the scorer's independent expected rates in all 9 arms;
exact left/right stimulus exchange; off arm zero leg input. Failed: claw "recruited" in left_only and right_only (claw
spikes fell vs stand in 12/12 pairs on each side, -148 +/- 35 and -166 +/- 27 per 3 s), the only failed checks.
P1 HOLDS: straight minus off DNa02 (L+R)/2 = +29.19 +/- 0.98 Hz (SD), 12/12 positive; straight 29.25 +/- 0.96 Hz (>= 5).
Straight minus stand +29.22 +/- 0.97, 12/12, so the increase is from the replayed movement. 29 Hz is above the highest of the
five real walking recordings (median 19.9, range 6.1-26.3).
Parts: touch only 30.38 +/- 0.60 Hz (touch alone reproduced the full response at the borrowed scale); hook/claw/club only
2.18 +/- 0.58 Hz.
P2 (descriptive): straight leans left, DNa02 L-R +7.39 +/- 1.82 Hz, yaw +26.8 +/- 7.1 deg/s, 12/12.
P3: NOT READABLE by the frozen rule (claw gate failed). Descriptively, left_only L/R 33.42 +/- 1.52 / 0.69 +/- 0.41 Hz, yaw
+124 +/- 7 deg/s; right_only 0.39 +/- 0.58 / 22.83 +/- 1.62 Hz, yaw -86 +/- 9 deg/s; sign swapped in 12/12 matched pairs. The
left response was larger; with exactly exchanged traces, stimulated-side spikes above stand were touch 19,213 / 15,132 and
hook 1,889 / 2,652 (L/R), and the map has 47/37 mapped touch cells and 25/36 hook cells. How much these counts explain the
output asymmetry is open.
Cannot show (adds to the list above): whether real flies use front-leg touch this way; whether the borrowed 280 Hz scale is
right (the main effect rests on it); whether the walking simulated fly would turn (open loop).
Next (reviewer): a pre-registered straight-replay sweep varying only touch amplitude (0, reduced levels, borrowed scale).
Picture: docs/results/2026-12-08-leg-senses-turn-cells.png.
