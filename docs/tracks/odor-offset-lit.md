# What real walking flies do when the odor stops, and what ours does (2026-11-29)

## Why
In the food test the fly reaches 1-4 mm of the first food in every trial, walks past it, ends
upwind of the food (no odor there) and keeps walking away (docs/tracks/walking-plume-lit.md).
Advice from Astra (GPT-6.2 Astra, high, read-only review of the repository, 2026-11-29): the
lost-smell search does fire after the odor is lost (24-37 turns in 5 s) but the fly still moves
0.6-11.2 mm farther upwind; the stand-in uses only the published model's OFF pathway, with its
baseline turns and its constant downwind steering set to zero (src/fly_reembodiment/cx_model.py,
confirmed).

## Real flies (helper reads, through a summarising fetch tool; figures not seen)
- Alvarez-Salvado et al. 2018 eLife 7:e37815 (text read, characters 0-200k of 385k): freely
  walking flies, wind 11.9 cm/s, 10 s pulses of 10% apple cider vinegar. "Following odor offset,
  flies exhibited more tortuous and localized trajectories" (Fig 1C), persisting for tens of
  seconds; angular velocity up, ground speed down (Fig 1F-G); "Upwind velocity also became negative
  after odor offset" (magnitude only in the figure; before vs after p = 0.063). Windows: before -30
  to 0 s, during 2-3 s, after 11-13 s from odor onset (1-3 s after offset). In plumes 56% of flies
  (37 of 66) found the source. The OFF response "did not have any component of orientation
  orthogonal to the wind direction".
- Bell & Wilson 2016 Neuron 91(2):425-438 (doi 10.1016/j.neuron.2016.06.011; PMC5217404): abstract
  only (full text blocked by bot checks): with optogenetic activation of single receptor types,
  attracted flies "walked upwind at odor onset and reversed at odor offset". No numbers read:
  turn size, latency, share of flies UNVERIFIED.
- Demir et al. 2020 eLife (see walking-plume-lit.md) has free-walking tracks with measured odor
  encounters (1.75 GB, needs the owner to download): the direct way to measure turn direction
  relative to wind as a function of time since the last odor encounter.

## Our fly (runs/tunnel-cxpiv, brain fly with the pivot search, 8 trials; runs/tunnel the published model)
Upwind velocity before / during / after (mm/s): real flies negative after offset; brain fly
-0.19 / 2.96 / 1.76; published model walking our body 1.47 after; published model as a point
0.1 after. In the brain fly the compass model's odor gate falls from 0.92 to 0.04 within 2 s of
offset and the search's OFF signal peaks at 0.38 at 2-3 s, so upwind steering stops; the fly keeps
walking roughly along its last heading (heading error to the goal 21-44 deg in the first 3 s, 105
deg only after 8 s). So the after-odor upwind drift is heading persistence: nothing turns the fly
back downwind, while real flies' upwind velocity turns negative.

## Next (needs real numbers first)
Measure from the Demir 2020 tracks how real flies turn relative to the wind after the last odor
encounter (direction bias, size, latency); then compare the pivot search and decide with the owner
whether the lost-smell stand-in should include it.
