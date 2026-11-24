# Food seeking: hand-made baseline and first whole-brain attempt — 2026-11-23

Computational pilot on the Windows host (x86-64 laptop, 64 GB RAM, Brian2 numpy CPU
runtime). Three seeds per condition. Nothing here is biological evidence about real
flies; it documents what this model does and why.

## Summary

- **Hand-made baseline works.** With a written left-versus-right odor rule and no
  neurons, the fly reaches all three food patches (at 1.00, 2.74 and 4.62 s of fly
  time) and stays upright.
- **The whole brain senses the odor but not its side.** Vinegar-odor receptor
  neurons of one antenna drive about 8,400 of 138,639 neurons, including the
  steering neurons DNa01/DNa02. In the unmodified v783 brain the left DNa02 fires
  and the right one does not, *whichever* antenna smells, so the fly turns left.
- **That fixed lean comes from left/right differences in this one brain's wiring,**
  amplified by the model. Balancing the wiring per cell type removes the lean.
- **Side information still does not reach the steering neurons.** With balancing plus
  the measured 40% ipsilateral release advantage, the first relay neurons favour the
  smelled side by about 4%, but DNa02 shows no detectable side difference. One
  untested explanation: the relay neurons fire at very high rates that barely change
  with odor strength, which compresses the side signal.

Two figures: [one-sided odor test](results/2026-11-23-olfaction-side-test.png) and
[four brain settings](results/2026-11-23-olfaction-four-settings.png). Compact numbers
and receipt hashes: [2026-11-23-olfaction.json](results/2026-11-23-olfaction.json).
Full receipts stay in Git-ignored `runs/`.

## Reproduce and watch

```powershell
uv run --frozen python scripts/watch_fly.py --scene food                # hand-made steering
uv run --frozen python scripts/watch_fly.py --scene food-brain --after  # whole brain steers
uv run --frozen python scripts/olfactory_steering_test.py --output runs/olf-orig
uv run --frozen python scripts/olfactory_steering_test.py --output runs/olf-bal --balance --ipsi-boost 1.4 --conditions "left antenna" "right antenna"
uv run --frozen python scripts/olfactory_wiring_check.py --output runs/olf-wiring.json --brain
```

`watch_fly.py` opens a MuJoCo window (use `--preview DIR` for stills without one).
`--after` computes first and opens a smooth replay; the whole-brain run took about
2.7 s of wall time per 20 ms of fly time on this host (about 1/135 of real time).
The odor scripts use the pinned FlyWire annotation table (see
[data/README.md](../data/README.md)); each 0.5 s whole-brain trial takes about a minute.

## What is real and what is hand-made

| Part | Source |
|---|---|
| Body, walking controller | FlyGym 2.1.0 NeuroMechFly and its hybrid turning controller (hand-designed VNC substitute) |
| Odor field | Hand-made: static `1 / (1 + (d / 2 mm)^2)` per food patch; no plume or wind |
| Odor inputs | Real FlyWire v783 IDs: ORN_DM1 and ORN_VA2, 69 left-antenna and 66 right-antenna neurons, [configs/circuits/olfactory_vinegar_v783.json](../configs/circuits/olfactory_vinegar_v783.json). Silencing DM1 (Or42b) virtually eliminated vinegar attraction and silencing VA2 (Or92a) reduced it markedly ([Semmelhack & Wang 2009](https://pmc.ncbi.nlm.nih.gov/articles/PMC2702439)). The annotation `side` is taken as the antenna of origin |
| Encoder (brain mode) | Hand-made: rate = 150 Hz × clip(1 + log10(I)/3, 0, 1) per antenna |
| Brain | Real v783 connectivity, Shiu/Eon LIF model, whole brain |
| Decoder (brain mode) | Hand-made: low-pass (0.1 s) left-minus-right DNa01+DNa02 rate → tanh(Δ/50 Hz) turn; ipsilateral sign as reported for DNa02 ([CIRCUITS.md](CIRCUITS.md)). Sees neural rates only |
| Walking speed | Hand-set in both modes; oDN1 (DNg97) and P9 (DNp09) stayed essentially silent |
| Hand-made steering (baseline) | (left − right) / mean odor, low-pass 0.08 s, gain 40, tanh; the side toward the food slows or steps backward |

## Results

### Hand-made baseline ([configs/food.toml](../configs/food.toml))

Three patches appear one after another. Found at 1.00, 2.74 and 4.62 s; path
49.3 mm; upright throughout; about 1/19 of real time in the recorded run (other
processes were running). An earlier run with a first, unfiltered version of the
rule found the patches at 1.20, 3.02 and 4.52 s.

### One-sided odor, whole brain, no body

Mean spikes in 0.5 s (3 seeds). "L / R" are the left- and right-side neurons.

| Brain setting | Odor rate | Odor on | DM1 relay L / R | DNa02 L / R |
|---|---|---|---|---|
| Original | 150 Hz | left | 138 / 128 | 26 / 1 |
| Original | 150 Hz | right | 134 / 128 | 25 / 0 |
| + 40% same-side release | 150 Hz | left | 142 / 127 | 25 / 1 |
| + 40% same-side release | 150 Hz | right | 135 / 132 | 24 / 0 |
| Original | 50 Hz | left | 123 / 117 | 25 / 0 |
| Original | 50 Hz | right | 126 / 117 | 27 / 0 |
| + 40% | 50 Hz | left | 128 / 116 | 23 / 0 |
| + 40% | 50 Hz | right | 123 / 120 | 27 / 1 |
| Balanced | 150 Hz | left | 132 / 131 | 9 / 10 |
| Balanced | 150 Hz | right | 132 / 133 | 7 / 12 |
| Balanced + 40% | 150 Hz | left | 137 / 131 | 7 / 8 |
| Balanced + 40% | 150 Hz | right | 132 / 137 | 5 / 8 |

In the original brain at 150 Hz, no odor gave zero spikes everywhere, and both
antennae together gave the same DNa02 pattern (29 / 0) with slightly higher relay
rates. DM1 relay neurons fire at about 230–285 Hz in every setting and barely change
when the odor rate drops from 150 to 50 Hz (the refractory limit is about 455 Hz).
In the balanced + 40% brain the DNa02 left-minus-right difference is 1.7 spikes per
0.5 s between the two odor sides, inside the 3–4 spike spread between seeds: no
detectable side signal.

### Where the left lean comes from

From `scripts/olfactory_wiring_check.py` on the pinned data:

- **Both antennae feed both sides.** This is real fly anatomy: most Drosophila ORNs
  project bilaterally ([Gaudry et al. 2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC3590906)).
- **The left relay neurons are larger in this brain.** Left DM1 PN: 8,105 input
  synapses, right: 6,218 (+30%); VA2: 4,798 vs 3,832 (+25%). Both are marked complete.
  Left-antenna ORNs give 44.7 synapses each to the same-side relay neurons and 28.2 to
  the other side; right-antenna ORNs give 29.3 and 40.3, because the left neurons
  receive more from both antennae.
- **Crossing inhibition is unequal.** AOTU019 left → DNa02 right: 216 synapses;
  AOTU019 right → DNa02 left: 121 (+78%). During one-sided odor (seed 0) the two
  DNa02 neurons receive similar excitation (about 7,100 vs 6,000 mV summed over
  0.5 s) but the right one receives far more inhibition (7,600 vs 4,700 mV), mostly
  from the left AOTU019 and left MBON32. A threshold neuron turns this into 26 vs 2
  spikes.

Whether the larger left neurons are this fly's individuality or a proofreading or
synapse-detection difference between hemispheres is **not established**. Real
neurons may also compensate for size: [Tobin et al. 2017](https://elifesciences.org/articles/24838)
found ORN→PN synapse number scales with PN dendrite size, and PNs receive more
same-side synapses. Real flies do show individual turning biases
([Buchanan et al. 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4450378)). Flies are
also attracted to vinegar in behavioural assays (Semmelhack & Wang 2009), which a turn
that ignores where the odor is would not produce; that is this document's inference,
not a reported measurement.

### Model variants used

Both are explicit, recorded changes applied after each `reset()`; the data files are
never altered.

- **Same-side release (+40%).** Every annotated ORN's connections onto same-side
  neurons are multiplied by 1.4 (47,108 neuron pairs), following the ipsilateral
  release advantage reported by Gaudry et al. 2013 (`FlyWireBrain.scale_connections`).
- **Left/right balancing** ([symmetry.py](../src/fly_reembodiment/brain/symmetry.py),
  `FlyWireBrain.scale_all_weights`). For each cell type with members on both sides,
  the left and right copies receive the same average input from each presynaptic
  group (type, same/opposite/midline side, sign). It rescales 12.8 M of 15.1 M rows,
  covering 50.3 M of 54.5 M synapses; 2.9 M synapses in groups present on only one
  side cannot be balanced and stay as they are, and a further 1.2 M go to untyped or
  midline neurons or to groups that were already equal. Factors span 0.58–2.5 (1st–99th
  percentile), with much wider tails (0.50 to 223). It checks out on the key
  connections: both relay neurons then receive
  identical same- and opposite-side input, and both AOTU019 → DNa02 crossings carry
  168.5 synapse-equivalents.

### Closed loop with the original brain

A 0.3 s smoke run of `configs/food_brain.toml` turned the fly 0.85 rad to the left
with 19 vs 3 steering-neuron spikes, as the open-loop test predicts. The first food
patch also lies to the left, so this short run is not evidence of odor-side sensing
either way. A full 3 s run
was started in the viewer but stopped by closing the window, so no complete
closed-loop brain run is recorded.

## Limitations

- One fly, one odor pair, three seeds; no statistics.
- The encoder, decoder, walking speed and odor field are hand-made. In the food scene
  the two antennae (about 0.215 mm apart) differ by about 1–2% at the 12.5 mm start
  distance, far less than the fully one-sided test.
- Every model neuron shares one set of parameters, with no noise source besides the
  Poisson input, no adaptation and no size compensation; transmitter signs are
  predictions.
- The 40% release factor comes from DM6/DM1 physiology in one study and is applied
  to all ORN types.

## Next steps (not done)

1. Weaker odor (5–10 Hz) on the balanced + 40% brain, so relay neurons respond in a
   graded range, to test whether side information then reaches DNa01/DNa02.
2. Repeat the one-sided test on a second animal (BANC, both hemispheres) to separate
   individuality from data differences.
3. Only if steering follows the odor side: a complete closed-loop run, more seeds,
   and comparison with the hand-made baseline.
