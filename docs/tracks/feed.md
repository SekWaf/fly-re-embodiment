# Track feed: mouth taste, eating, stopping, walking speed (2026-11-28)

Plain summary. Pre-registered plan and numbers: `runs/feed-calibration/PLAN.md` and
`summary.json` (main checkout, not committed). Code: `src/fly_reembodiment/feeding.py`,
`scripts/feed_calibration.py`, `scripts/build_feeding_manifest.py`, groups in
`configs/circuits/feeding_v783.json`. 8 seeds, open loop (no body), whole brain, with shuffled-wiring
and silenced-relay controls, with and without the smell input active.

## What the fly's mouth touches
In the FlyGym body the labellum is the `c_haustellum` segment, about 0.4 mm behind and 0.3 mm
below the antennae (it is not extended in the model). `LabellumTasteSense` drives the labellar
sugar neurons (50 Hz) and bitter neurons (40 Hz) while that point is inside the food patch. Water
neurons are no longer driven (water and sugar share a path). Sugar rate: labellar sugar cells fire
at least 30-50 spikes/s to 100 mM sucrose (Charlu et al. 2013 Nat Commun 4:2042, seen only in a
search summary: UNVERIFIED). Bitter rate: UNVERIFIED, no number found.

## Results
- Eating: with no smell, sugar taste drives MN9 by +28.6 Hz (all proboscis motor neurons +10.8 Hz),
  8/8 seeds above shuffled wiring, 0 Hz when the relay is silenced, bitter alone 0 Hz, sugar+bitter
  lower than sugar. With smell on (as in the loop) the effect is small: MN9 +3.1 Hz, below the
  pre-set 5 Hz bar. But summing all 24 proboscis motor neurons over 0.2 s still separates sugar from
  no sugar: threshold 3 spikes gave 0 false alarms in 192 windows and caught 100 % of sugar windows
  with smell on (MN9 alone only 31 %). So the eat decision uses the 24-neuron group.
- Stopping: no brain stop signal. Candidate GABAergic walk-OFF neurons (CB0283, CB0580, PVLP020,
  CB0013, CB0021, DNg64, DNge054; found by connectivity because the real Foxglove/Bluebell IDs were
  not available) do not rise with sugar, and oDN1 (DNg97) and P9 (DNp09) do not drop. Silencing the
  candidates raises oDN1 by 14 Hz, so they restrain it all the time. In the fly the stop on food
  sits partly in the nerve cord (brake neurons), absent here. The stop is therefore a stand-in tied
  to the eating decision.
- Speed: fails, and backwards. With the walking-state drive on, smell input lowers oDN1 by 70 Hz
  (of 77), P9 by 50 Hz (of 69), DNa02 by 23 Hz (of 78); the real fly walks faster in odor
  (Alvarez-Salvado et al. 2018, direction only; mm/s values UNVERIFIED). The fixed forward drive stays.
  This also means oDN1/P9 are suppressed whenever the loop smells food: that explains why they
  were near silent in earlier loop runs.

## Provenance
Brain: eat decision from proboscis motor neurons. Hand-made: labellum contact geometry, taste
rates, 0.2 s window, 0.4 s hold, walking-state drive (400 Hz x 2 mV on DNa01/02/P9/oDN1 in the
calibration). Stand-in: the stop. Not carried: speed readout (class exists, unused).

## Not checked
Closed-loop runs came later (docs/FOOD_SEEKING.md step 19: runs/feed-closed, feed-timing, feed-brake, feed-brake2). Still not checked: the real Sapkal et al. IDs; how fast flies stop on sugar
(Sapkal 2024 reports latencies only in a figure). Proboscis extension in the body was added
afterwards (docs/FOOD_SEEKING.md step 20, `src/fly_reembodiment/proboscis.py`): still not checked
are the real extension timing and the muscle each of the 24 motor neurons drives.
