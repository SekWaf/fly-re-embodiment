# Step 2 quick checks: does wind direction reach the navigation centre below threshold? (written before running, 2026-11-28 16:35)

Research doc step 2 (gap 1). Owner decision (2026-11-28): background firing may be added only
where needed (the navigation centre), and only if this step shows silence is the blocker.

Real flies (read on PMC this session):
- Wind-direction ring neurons R1 and R3a fire 4.5 +- 1.7 and 5.2 +- 2.7 spikes/s at rest; wind from
  their own side suppresses them, wind from the other side excites them; they rotate the compass
  (Okubo et al. 2020, Neuron 107, Results). FlyWire types used: ER1, ER3a (all subtypes).
- Ventral PFNs (PFNa, PFNm, PFNp) are tuned to wind 45 deg on their own side and rest strongly
  depolarised (P-F1N3 -18.0 +- 1.0 mV, E-PG -29.4 +- 1.5 mV, Table 1; a figure legend says
  -25 mV: unresolved) (Currier et al. 2020, eLife 9:e61510).

Run (scripts/wind_sub_test.py): source brain (fast engine), open loop, seeds 400-403. Per seed:
odor off/on (6 vinegar glomeruli at 100 Hz, as runs/nav-odorwind) x wind none or from 8 directions
(Johnston's organ zone C/E, 80 Hz as in the loop). 1 s per trial, first 0.2 s left out; for each
left/right group: spike rate and mean depolarisation above rest (-52 mV), sampled every 10 ms.

Judged once (judge): for ER1 and ER3a (preferred direction: contralateral, 270 deg for the left
side and 90 deg for the right) and PFNa (45 deg ipsilateral):
- "silence is the blocker" for a group side if, with odor off, the first-harmonic tuning of its
  depolarisation over the 8 directions is >= 0.5 mV with the preferred direction within 90 deg of
  the measured one, while it fires < 1 Hz at every direction, in >= 3 of 4 seeds.
- If any of ER1/ER3a/PFNa meets it on both sides: the owner-approved targeted background is used
  in a next, separately pre-registered test (measured baseline rates where known: R1 4.5 Hz,
  R3a 5.2 Hz). If none meets it and the tuning is < 0.5 mV, wind direction does not reach the
  navigation centre even below threshold: silence is not the (only) blocker; report the stage
  where the tuning disappears.
Reported, not judged: tuning of every group (WED-to-compass and LAL-to-PFN stages, hDeltaC/K,
FB5AB, PFL3, DNa02), DNa02 left-minus-right curve over the 8 directions with and without odor,
and synapse shares per stage (wiring).

## Note before judging (2026-11-28 18:05)

Seeds 400 and 401 stopped with a MemoryError at 16:37 (the computer was running the 32-trial
tunnel batch and four helper runs at the same time). They are re-run with the same seeds and
nothing else changed (jobs-rerun.txt, logs-rerun/). The judgement waits for all four seeds;
a judge printed by the first batch with only seeds 402 and 403 does not count.

## Result (judged once, 2026-11-28 18:45, seeds 400-403)

**Silence is NOT the blocker for any wind group.** Wind direction does not reach the navigation
centre even below threshold:

| Group (odor off, mean of 4 seeds) | depolarisation tuning over 8 winds | spikes |
|---|---|---|
| Johnston's organ zone C / E (the input) | 0.06-0.6 mV | 40 Hz tuning, up to 80 Hz, at the set directions |
| LNO (relay to PFNa) | 0.04-0.21 mV | up to 1.5 Hz |
| ER1 (wind ring neurons) | 0.002 mV | 0 |
| ER3a | 0.000 mV | 0 |
| PFNa / PFNm / PFNp | 0.000-0.002 mV | 0 |
| EPG (compass) | 0.04 mV | 0 |
| PFL3 | 0.005 mV | 0 |
| DNa02 (steering) | 0.25-0.35 mV | 0 |

At rest (no wind, no odor) every recorded group sits exactly at -52 mV: the model has no noise.
So by the plan's rule the owner-approved navigation-centre background would not help: there is no
wind signal there for it to lift above threshold. The direction signal is lost between the wind
neurons of the antenna and the ring neurons, i.e. in the first relays (wedge/AMMC and lateral
accessory lobe), which this test did not record. Only DNa02 keeps a small sub-threshold wind
tuning (right DNa02 prefers 224-261 deg in all four seeds), through a route outside the
navigation centre.
With odor on, DNa02 left fires 55 Hz and right 0 Hz at every wind direction (left-minus-right
50-58 Hz, flat over direction): the odor drive is lopsided and ignores the wind.
Next (exploratory, not judged): find the first relays of the antenna's wind neurons in the
wiring and record them.
