# Food seeking: hand-made baseline and first whole-brain attempt — 2026-11-23

Computational pilot on the Windows host (x86-64 laptop, 64 GB RAM, Brian2 numpy CPU
runtime). Three seeds per condition unless stated. Nothing here is biological evidence about real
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
  smelled side by about 4%, but DNa02 shows no detectable side difference.
- **Why (tested 2026-11-24):** excitatory feedback inside the model's antennal lobe
  makes it switch fully on at any odor, so the relay carries no side. Weaker odor
  does not help. With that feedback removed as a diagnostic, the relay matches
  measured responses, but DM1 and VA2 alone then no longer reach the steering neurons.
- **With a measured relay and all six vinegar channels, the smelled side reaches the
  steering neurons (2026-11-24, pre-registered, p = 0.00016),** toward the odor. It
  needs a large left/right difference (about 20–50% between the antennae; flies were shown to
  turn toward a stimulus on ONE antenna only, which gave a 5% asymmetry in total receptor
  input to the two brain sides; Gaudry et al. 2013, full text checked 2026-11-26), and the food arena offers about 0.5%. Removing only connections that measurements exclude is
  not enough; one remaining feedback factor is fitted.
- **Eon Systems-style scene (2026-11-24): grooming and eating work, smell steering
  does not.** With a yellow smell cloud, dust and taste added, the brain grooms when
  dusted (16 of 16 runs, all dust cleared) and its feeding neuron fires on the food,
  but the fly reached the food in 2 of 34 runs across five batches of hand-tuning.
- **Wind-guided search (2026-11-25, owner's choice): the whole Eon-style sequence runs,
  steered by a published walking-fly model, not by the brain.** Wind carries an odor
  plume from the food; the Álvarez-Salvado et al. 2018 model turns the fly upwind while
  it smells. The whole brain senses smell, touch and taste, grooms (8 of 8 runs, all
  dust cleared) and eats (MN9 fires only while eating). The fly reached the food in
  5 of 16 runs without the brain and 2 of 8 with it (6 s runs).

Two figures: [one-sided odor test](results/2026-11-23-olfaction-side-test.png) and
[four brain settings](results/2026-11-23-olfaction-four-settings.png). Compact numbers
and receipt hashes: [2026-11-23-olfaction.json](results/2026-11-23-olfaction.json).
Full receipts stay in Git-ignored `runs/`.

## Reproduce and watch

```powershell
uv run --frozen python scripts/watch_fly.py --scene food                # hand-made steering
uv run --frozen python scripts/watch_fly.py --scene food-brain --after  # whole brain steers
uv run --frozen python scripts/watch_fly.py --scene food-brain --after --balanced --ipsi-boost 1.4
uv run --frozen python scripts/watch_fly.py --scene food-brain --after --balanced --ipsi-boost 1.4 --all-senses
uv run --frozen python scripts/senses_check.py --output runs/senses-check-new.json --seeds 0 1
uv run --frozen python scripts/watch_fly.py --replay runs/watch-food-brain-...  # reopen, no recompute
uv run --frozen python scripts/olfactory_steering_test.py --output runs/olf-orig
uv run --frozen python scripts/olfactory_steering_test.py --output runs/olf-bal --balance --ipsi-boost 1.4 --conditions "left antenna" "right antenna"
uv run --frozen python scripts/olfactory_wiring_check.py --output runs/olf-wiring.json --brain
```

`watch_fly.py` opens a MuJoCo window (use `--preview DIR` for stills without one).
In the food scenes the replay shows what the fly's two compound eyes see (FlyGym's 721
lenses per eye, one brightness each) in a panel above the fly's head, with an arrow to each
eye, and a live picture of the whole brain at the bottom left: every neuron is a dot at its
FlyWire annotation position (seen from behind), lit for 0.1 s after each spike, from the
run's own record (`brain_activity.npz`, fast engine). Eye pictures are the brain's input
only when the run has sight (`--all-senses`; `--eye-lamina` drives each L1-L3 lamina cell from
its own lenses, sign-corrected, see `src/fly_reembodiment/senses.py`); otherwise the panel
says the eyes are not wired. Live runs never get display-only eyes: adding eye cameras moved
the body by 0.3 um in the first 20 ms (2026-11-27). `--no-eye-view` leaves the eye panel out.
`--replay RUN --video FILE.mp4 --follow` records a replay without a window.

Every food run saves `checkpoint.pkl` at its end (brain voltages, synapses, delay queue and
random state; MuJoCo state; leg controller; plume and other sense states).
`--continue RUN --duration 40` continues it with the same settings and computes only the new
seconds; a continued run matches one computed straight through (checked 2026-11-27,
0.3 s + 0.3 s against 0.6 s, with and without sight).
Each run saves `replay.npz` beside its trace, so `--replay` reopens it without recomputing.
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

### Weaker odor does not help (2026-11-24)

Test written down before running (`runs/olf-dose/PLAN.md`, Git-ignored): balanced +
40% brain, odor on one antenna only at 2, 5, 10 and 20 Hz per receptor neuron, seeds
0–5, 0.5 s. Measure: steering spikes (DNa01 + DNa02) left minus right; a side signal
only if two-sided Mann-Whitney p < 0.0125 (0.05 over four rates) with more left
steering for left odor. Summary: `scripts/olfactory_dose_summary.py`,
`runs/olf-dose/summary.json`, [figure](results/2026-11-24-odor-dose.png).

| Odor rate | p (steering, left vs right odor) | Relay neurons, Hz (smelled side / other side) |
|---|---|---|
| 2 Hz | 0.13 | 175 / 170 |
| 5 Hz | 0.11 | 195 / 192 |
| 10 Hz | 0.69 | 202 / 199 |
| 20 Hz | 0.47 | 209 / 206 |
| 150 Hz (earlier run, 3 seeds) | 1.00 | 255 / 245 |

Relay rates are the mean of the DM1 and VA2 projection neurons, averaged over both
odor sides.

- **No side signal at any rate.** DNa02 alone reached p = 0.04 at 5 Hz, but with
  the wrong sign (left odor gave more right DNa02) and above the threshold.
- **The relay neurons act as a switch, not a dial.** With no odor they are silent;
  the weakest odor tested already drives them to about 170–180 Hz, and a 75-fold
  stronger odor adds only about 45%. Odor on one antenna only, the largest possible
  input difference, leaves the two sides' relay neurons within about 2–4% of each
  other. Real walking flies turn toward a 5% asymmetry in total receptor input to the
  left and right antennal lobes ([Gaudry et al. 2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC3590906);
  lobe input, not the difference between the antennae).
- **Lowering the odor further would not be realistic.** Real receptor neurons fire
  without odor, most maxillary-palp neurons at 3–13 Hz
  ([recordings](https://pmc.ncbi.nlm.nih.gov/articles/pmid/10341252)); this model
  has no spontaneous receptor firing, and 2 Hz already brings the relay near its top.
  Real relay neurons saturate too, but lateral inhibition keeps them graded with
  total receptor input ([Olsen et al. 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2866644)).
- Why this model's relay switches on fully is not established here. Untested
  candidates: the single synapse strength used for every connection (0.275 mV per
  synapse, so receptor-to-relay connections with about 30–45 synapses are very
  strong), and excitation within the antennal lobe. The diagnostics below test both.

### Why the relay acts as a switch (2026-11-24, diagnostics)

Target: measured DM1 relay responses, Olsen, Bhandawat & Wilson 2010
([Fig. 1B, Eq. 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC2866644)): relay rate =
Rmax · r^1.5 / (r^1.5 + σ^1.5) for receptor rate r, over 500 ms of odor. For DM1,
Rmax ≈ 144 and σ ≈ 45 spikes/s; these two values come from a summary of the paper and
match the plotted curve by eye (about 45 Hz relay at 25 Hz receptor input, 125 Hz at
110 Hz). The paper attributes the saturation to short-term depression at
receptor-to-relay synapses and the relay neurons' refractory period.

Test: DM1 receptor neurons of both antennae driven at 10, 25, 50 and 100 Hz; every
receptor neuron's output multiplied by a factor; balanced + 40% brain, 0.5 s, seeds 0
and 1 (`scripts/al_calibration.py`, `scripts/al_calibration_summary.py`,
`runs/al-cal/summary.json`, [figure](results/2026-11-24-relay-calibration.png)).

| Setting | DM1 relay | Unstimulated VA2 relay | DNa02 |
|---|---|---|---|
| Signs as in the source data, receptor factor 0.01–0.32 | 0 or 214–246 Hz, nothing between; best error 69 Hz | 0 or 166–176 Hz | 0 or 13–21 Hz |
| Local neurons re-signed by annotated transmitter, factor 0.04–1 | 0 or 180–263 Hz | 0 or 66–70 Hz | 0 or 31–41 Hz |
| Diagnostic: excitatory feedback inside the antennal lobe cut, factor 0.16 | 14, 44, 74, 113 Hz (measured 14, 42, 78, 111); error 2.5 Hz | 0 Hz | 0–3 Hz at every factor |

- **The switch comes from excitatory feedback inside the antennal lobe.** With the
  source signs, every receptor strength gives either silence or full firing, and
  activity spreads to the unstimulated VA2 channel. Re-signing the 24,297 connection
  rows whose local-neuron transmitter (acetylcholine +, GABA and glutamate −)
  disagrees with the source sign reduces the spread but keeps the switch. Removing
  the 123,352 excitatory connections from local and relay neurons onto antennal-lobe
  neurons, plus receptor-to-receptor excitation, makes the relay graded, and one
  receptor factor (0.16) then matches the measured curve.
- **With a realistic relay, the odor no longer reaches the steering neurons.** In the
  diagnostic setting DNa02 fires 0–3 Hz at every factor. So in this model the odor
  drives the steering neurons only through the antennal lobe's all-at-once
  ignition, which carries no left/right information.
- Removing real connections is not a model fix: they exist in the data. It only
  locates the cause. The model gives every synapse the same strength and has no
  short-term depression, which may make these feedback connections far stronger
  than in the fly (untested).
- The re-sign and cut options in `al_calibration.py` are diagnostics. The closed loop
  can use the cut or measured variant only when asked (`--antennal-lobe`, see below);
  the default configuration does not.

### Brain path, step 1: measured antennal lobe and the side signal (2026-11-24)

Measured facts used (read in the papers):

- Excitatory local neurons excite relay neurons through gap junctions, not chemical
  release: the effect is abolished by a gap-junction mutation and not weakened by
  blocking release (Cd²⁺) or by the nicotinic blocker mecamylamine
  ([Yaksi & Wilson 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2954501)). The model
  has no gap junctions, so this lateral excitation is missing, not replaced. Huang et
  al. 2010 (abstract only, not read in full) also report a cholinergic component.
- Relay neurons of different glomeruli are not coupled
  ([Kazama & Wilson 2009](https://pmc.ncbi.nlm.nih.gov/articles/PMC2751859)).
- Receptor neurons fire in the antenna; inputs onto their terminals in the brain act
  presynaptically (GABA presynaptic inhibition, Olsen & Wilson 2008, Nature; not
  re-read here). Removing excitation onto receptor terminals is an assumption.
- Apple cider vinegar at 3 ppm excites six glomeruli: DM1, DM4 and DP1m robustly, DM2,
  VA2 and VM2 to varying degrees
  ([Semmelhack & Wang 2009](https://pmc.ncbi.nlm.nih.gov/articles/PMC2702439)). All
  tests before this section drove only DM1 and VA2.
- Shiu et al. 2024 treat dopamine, octopamine and serotonin neurons as excitatory
  ("assigned to the excitatory category"). Many antennal-lobe local neurons have a
  low-confidence serotonin or dopamine prediction (confidence 0.25–0.6) while the
  annotation's literature column lists them as cholinergic.

Code: `src/fly_reembodiment/brain/antennal_lobe.py` (variants `source`, `measured`,
`cut`, plus a receptor factor and a feedback factor), `scripts/olfactory_trace.py`,
`scripts/olfactory_trace_summary.py`, `scripts/olfactory_side_figure.py`,
`scripts/build_vinegar_manifest.py` →
[configs/circuits/olfactory_vinegar6_v783.json](../configs/circuits/olfactory_vinegar6_v783.json).
Figures: [relay calibration](results/2026-11-24-relay-calibration.png) (all variants)
and [odor side](results/2026-11-24-odor-side.png).

**Relay calibration** (DM1 receptors of both antennae, 10/25/50/100 Hz, 2 seeds; measured
14/42/78/111 Hz):

| Setting | DM1 relay, Hz | Local neurons, mean Hz | DNa02, Hz |
|---|---|---|---|
| Measured: three groups removed (160,980 local-to-relay, 12,538 relay-to-relay across glomeruli, 95,001 onto receptor terminals synapses) | still a switch: 0–4 at most settings, then 56–213 (one point at 18) | 92–101 (switched on) | 9–23, about 21 at most odor strengths |
| Measured, and remaining feedback ×0.03, ×0.1 or ×0.3 (fitted), receptor ×0.16 | 14/44/70–74/110–114 (error 2.5–4 Hz) | 0–0.9 | 0–4 |

Removing only what measurements exclude moves the switch from the relay neurons to
the local neurons: their own excitatory loops (local-to-local and relay-to-local)
switch them all on, which silences the relay and drives DNa02 at about 21 Hz with no
side. Scaling the remaining feedback down to 30% or less gives the measured relay
curve. That factor is fitted, not measured; any value from 0.03 to 0.3 fits equally
well, and local neurons then barely fire (real local neurons respond to odors; their
rates were not used as a target).

**Side test, one antenna, six vinegar channels, 50 Hz** (pre-registered in
`runs/olf-trace/confirm/PLAN.md` before running): relay matched to the measured curve
(diagnostic cut, receptor ×0.16), seeds 3–10.

| | Steering spikes, left minus right (0.5 s) | DNa02 odor side / other side |
|---|---|---|
| Odor on the left antenna | 11, 20, 15, 8, 12, 5, 13, 9 | 16.5 / 0.0 Hz |
| Odor on the right antenna | −11, −8, −1, −4, −7, −5, −12, −10 | 13.0 / 0.8 Hz |

p = 0.00016 (two-sided Mann-Whitney), all 16 trials steer toward the odor side. With
the measured variant and feedback ×0.1 instead of the cut (seeds 0–3, not
pre-registered): 5, 8, 8, 11 vs −6, −9, −5, −5, p = 0.03. With only DM1 and VA2 driven,
the same relay produces no steering spikes at all (seeds 0–2), which explains the
"odor no longer reaches the steering neurons" finding above: two of six vinegar
channels are too few. Layer by layer, the side is carried by the relay neurons (14 vs
5 Hz) and their first targets (3.5 vs 0.4 Hz), mostly lost in the broad second layer
(4.8 vs 4.3 Hz), and present again at DNa02.

**How small a difference survives** (other antenna at a fraction of 70 Hz, 4 seeds per
side, not pre-registered):

| Other antenna | p | Steering, odor left / odor right (medians) |
|---|---|---|
| silent (50 Hz, above) | 0.00016 | 11.5 / −7.5 |
| 50% weaker | 0.03 | 7.5 / −3.0 |
| 20% weaker | 0.06 | 6.5 / −1.0 |
| 5% weaker | 0.31 | 5.5 / 3.5 |

Real walking flies turn toward a 5% asymmetry in total receptor input to the two
antennal lobes ([Gaudry et al. 2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC3590906));
in that experiment light or odor reached ONE antenna only, and the 5% is the resulting
difference in total receptor input to the two brain sides (full text checked 2026-11-26,
after an outside review; the earlier text compared it directly with differences between
the antennae, which is wrong). The paper shows no turning on a few-percent difference
between the antennae. In the food
scene the antennae differ by about 1.6% in odor at the start, which the hand-made
log encoder turns into about 0.5% in receptor rate (70.1 vs 69.8 Hz). Model and fly
are measured here in different units, so "less sensitive than a fly" is not
established; the arena's difference is in any case far below what flies were shown to use. A left lean remains: at 5% both odor sides give positive (leftward)
steering, mostly from left DNa01.

**Closed loop, first look** (`runs/closed-loop-vinegar6/PLAN.md`, seeds 0–2, 3 s,
cut variant, receptor ×0.16, six channels, smell only):

| Food | Final y, mm (seeds 0, 1, 2) | Food found |
|---|---|---|
| ahead-left | 31.3, 13.7, 21.8 | seed 2 at 1.12 s |
| ahead-right | 13.7, 6.3, 7.3 | none |

All six runs end left of the start line (the left lean), but in each seed the
food-left run ends further left. A pre-registered repeat with seeds 3–8 is below.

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
closed-loop run of the original brain is recorded.

### Closed loop with the balanced + 40% brain

One complete 3 s run (seed 0; run twice with identical results, 437 and 475 s of
wall time). The fly found no food. It walked roughly straight for about 1.3 s,
passing 5.7 mm from the first patch (which lies ahead-left) at 1.0 s, then turned
right by 87° away from it, ending 23.4 mm from the patch after a 41.2 mm path.
Steering neurons: 71 left / 87 right spikes. The left antenna's receptor drive
exceeded the right by 0.4% on average (−0.6% to +1.4%), so the turns follow the
steering neurons' own fluctuations, not the odor side. This matches the open-loop
result above; with one seed it is not a statistical claim.

### Sight and taste added (2026-11-23)

`--all-senses` adds two more real input populations from
[senses_v783.json](../configs/circuits/senses_v783.json), built by
`scripts/build_senses_manifest.py`:

- **Sight.** FlyGym's compound eyes (721 ommatidia per eye) render the arena;
  each food patch is a yellow blob the eyes can see (hidden from the main camera,
  which draws its own). 10,582 photoreceptors (R1-6, R7, R8) are split per eye into
  sky, middle and floor bands by their dorsal-ventral position in FlyWire; each is
  driven at 50 Hz × its band's brightness. 273 ocellar photoreceptors get the sky
  band. Hand-made: real photoreceptors are graded, not spiking; position along the
  eye's front-back axis is not used.
- **Taste.** While the fly is on food, 57 sugar and 30 water taste neurons fire at
  100 Hz (Shiu et al. 2024 drove sugar neurons at 10–200 Hz). That the food holds
  sugar and water is an assumption. The feeding motor neuron MN9 (Shiu's root
  720575940660219265, type CB0701 here, both copies) is read out.
- **Touch, hearing, wind, gravity, temperature, humidity: not connected.** Nothing
  in the simulated arena touches the head or antennae, and there is no sound, wind,
  heat or humidity; leg touch is sensed by neurons in the nerve cord, which this
  brain dataset does not contain. Wiring them anyway would mean inventing stimuli.

Whole brain, no body, 0.5 s, seeds 0 and 1 (`scripts/senses_check.py`,
`runs/senses-check.json`). MN9 spikes are left / right copy:

| Brain | Input | MN9 spikes | DNa01+DNa02 L / R |
|---|---|---|---|
| Original | nothing | 0 / 0, 0 / 0 | 0 / 0, 0 / 0 |
| Original | taste | 22 / 31, 9 / 16 | 3 / 0, 19 / 3 |
| Original | standing view of the arena | 0 / 0, 0 / 0 | 0 / 0, 0 / 0 |
| Balanced + 40% | taste | 12 / 16, 4 / 4 | 2 / 0, 13 / 16 |
| Balanced + 40% | standing view of the arena | 0 / 0, 0 / 0 | 0 / 0, 0 / 0 |

Taste reaches the feeding neuron, as Shiu et al. reported for this model. The
arena view drives 10,855 inputs yet no steering or feeding spikes within 0.5 s, in
line with Eon's report that vision did not substantially affect their behaviour
([UPSTREAM_AUDIT.md](UPSTREAM_AUDIT.md)).

**Closed loop, balanced + 40% brain, 3 s,** with the food as configured (first patch
ahead-left) and mirrored (`--mirror-food`, ahead-right). "Ends on" is the side of the
start line where the fly finished.

First look, seeds 0–2:

| Senses | Food side | Closest approach (mm) | Ends on | Found first food |
|---|---|---|---|---|
| Smell only | left | 5.73, 8.70, 8.89 | right, right, right | 0 of 3 |
| Smell only | right | 1.20, 2.73, 1.37 | right, right, right | 1 of 3 |
| Smell + sight + taste | left | 1.31, 4.01, 5.53 | left, left, left | 0 of 3 |
| Smell + sight + taste | right | 5.93, 8.86, 0.34 | right, left, right | 1 of 3 |

With all senses the fly ended on the food's side in 5 of 6 runs; with smell only it
drifted right in all 6. Six runs are too few to call either an effect, so the test
below was written down before more runs (`runs/sight-test/PLAN.md`, Git-ignored):
final sideways position, food left versus food right, two-sided Mann-Whitney U,
a real difference only if p < 0.05; smell only as the control.

**Repeat test, seeds 0–12 with all senses (13 runs per food side) and 0–7 with smell
only (8 per side)** (`scripts/sight_test_summary.py`,
[figure](results/2026-11-23-sight-test.png); per-run values in
`runs/sight-test/summary.json`). Sideways position: + = left of the start line.

| Senses | Median final sideways position, food left / food right (mm) | p | Ends on food's side | Found first food |
|---|---|---|---|---|
| Smell only | −8.4 / −17.2 | 0.51 | 9 of 16 | 1 of 16 |
| Smell + sight + taste | +8.7 / +2.2 | 0.09 | 15 of 26 | 3 of 26 |

- **Not confirmed.** With all senses p = 0.09, above the pre-set 0.05. The 20 new
  all-senses runs (seeds 3–12) ended on the food's side in exactly 10 of 20, so the
  first 5 of 6 did not repeat and was most likely chance. A small effect is not
  excluded: all-senses runs end anywhere from −16 to +23 mm, and 13 runs
  per side can only show a large shift.
- The smell-only right drift was also partly chance: with seeds 0–7 it ends right in
  11 of 16 runs. With all senses the fly ends left in 16 of 26 runs whichever side
  the food is on. Neither count was part of the pre-set test.
- This matches the no-body test above, where a standing view of the arena produced
  no steering spikes.
- Three all-senses flies reached the first food (mirrored seed 2 at 1.04 s, seed 8
  at 1.28 s, mirrored seed 9 at 1.08 s) and tasted it for the full 0.4 s of eating;
  MN9 fired 0, 2 and 0 spikes. MN9 is read out correctly.
  Without a body, smell at 140 Hz on both antennae lowers the taste response
  (balanced + 40%, 0.5 s: 12 / 16 → 5 / 5 and 4 / 4 → 4 / 3 spikes,
  `runs/senses-check-smell.json`) but does not silence it. In 20 ms steps
  (balanced + 40%, seeds 0–2), MN9 fires mainly in a burst 20–80 ms after all
  inputs switch on together from rest (9, 6 and 0 spikes), then stays silent. When
  smell and sight have already run for 1 s, as in the closed loop, 0.4 s of taste
  gives 0, 2 and 2 spikes. So the near-silence in the closed loop matches the model: once smell
  and sight are active, taste barely reaches the feeding neuron. Whether real flies
  behave this way is not established here.

Run folders (Git-ignored, each with `replay.npz` for `--replay`):
`runs/watch-food-brain-20261124T004716Z` and `…T012949Z`,
`…-seed2-variant-…T013635Z`, `…T012115Z`, `…-seed{1,2}-variant-allsenses-…T013635Z`,
`…-seed{0,1,2}-variant-allsenses-mirrored-…T014525Z` and
`…-seed{0,1,2}-variant-mirrored-…T015241Z`; seeds 3–12 are
`…-seed{N}-variant[-allsenses][-mirrored]-…` (full list per group in
`runs/sight-test/summary.json`). Folders ending `T014419Z` are runs that ran out of
memory (six brains at once) and are incomplete.

### Eon Systems-style scene (2026-11-24)

The owner asked to reproduce Eon Systems' embodied-fly video
([write-up](https://eon.systems/updates/embodied-brain-emulation),
[video post](https://x.com/alexwg/status/2030217301929132323)). Eon has published no
code for it (checked: their public repositories hold brain benchmarks only), so this
rebuilds it from the write-up and the video. The video (42 s, edited clips) shows a
stylised arena, a yellow haze around banana slices, white dust, a fly walking toward
the food, grooming its antennae, and eating. The write-up says the fly navigates with
"invisible taste cues", that olfaction can be wired in the same way, that steering is
read from DNa01/DNa02, forward speed from oDN1, grooming from antennal descending
neurons, feeding from MN9, and that the brain-to-body mappings were chosen by hand.
On vision (re-read 2026-11-26): Eon computes the visual system with the Lappalainen et al.
2024 model (FlyVis) and feeds its activity into the matching FlyWire neurons, and states
that these activations are "somewhat 'decorative'" and do not currently substantially
influence behaviour. Their fly finds food by taste, not sight. The write-up gives no
success rate or run count for the video.

What was added (all optional, `scripts/watch_fly.py --scene food-brain ...`):

| Flag | What it does |
|---|---|
| `--odor-cloud R W` | Each food's smell is confined to a cloud of radius R mm with a logistic edge W mm wide, drawn as a yellow haze at the field's own contours. Hand-made, not plume physics |
| `--dust T...` | Dust lands on the antennae at these times; antennal touch neurons fire at 200 Hz times the dust level; the project's grooming decoder reads aDN1; while it reports grooming the fly stops and moves its forelegs (the project's hand-made foreleg motion, not recorded grooming) and the dust clears |
| `--dust-both` | Drive the JO-C and JO-E neurons of both antennae (433, `configs/circuits/dust_jo_ce_both_v783.json`, built by `scripts/build_dust_manifest.py`) instead of the grooming circuit's 69 left-antenna ones |
| `--dust-constant` | Touch neurons fire at the full rate until the dust is gone, not in proportion to the dust left |
| `--taste` | Sugar and water taste neurons fire while the fly is on the food (MN9 read out) |
| `--steer-scale`, `--steer-tau` | Hand-set decoder gain and smoothing |
| `--steer-lean B` | Subtract B × (left + right) steering rate (built and tested, not used: see below) |
| `--duration S` | Run length in simulated seconds (default 3) |
| `--follow`, `--video`, `--clean` | Close follow camera and MP4 export of a replay |

Scoring: `scripts/eon_scene_tally.py` (one row per run, from the queue logs);
`scripts/food_paths_compare.py --groups eon_original eon_balanced` (all runs from above).

Findings:

- **Taste does not steer in this brain.** One-sided taste, 100 Hz, 0.5 s, 3 seeds
  (`scripts/taste_side_test.py`, `runs/taste-side/`): leg taste neurons ascending to
  the brain (`SA_VTV_pro_meso_meta`) gave 0–3 steering spikes; labellar sugar neurons
  gave none, while MN9 fired 36 spikes. Taste drives feeding, not turning.
- **A smell cloud with a sharp edge gives the antennae a large left/right difference.**
  Along a straight path past a food 6 mm to the side, the receptor rates differ by at
  most 1–2% in the smooth field but 35–42% at a 0.3 mm cloud edge (scratch estimate,
  both encoders); the brain distinguished 50% in the open-loop test above. The
  difference exists only while the antennae straddle the edge.
- **Left/right balancing switches the one-antenna grooming circuit off.** JON-CE
  (69, left antenna) at 200 Hz, 0.5 s, whole brain, seeds 0–1: original wiring and the
  cut antennal lobe alone give aDN1-right 28–30 Hz and aBN1 68–70 Hz; with balancing
  (alone or combined) aDN1 is 0 Hz and aBN1 42–46 Hz. Why was not investigated.
- **Dust on both antennae brings grooming back in the balanced brain, if strong.**
  All 433 JO-C/E neurons, 0.5 s, seeds 0–1, balanced brain with the cut antennal lobe:
  at 200 Hz aDN1 fired 20–22 Hz (right) and 12 Hz (left), aDN2 12–20 Hz; at 100 Hz
  aDN1 was silent. The original brain at 100 Hz gave aDN1-right 8–10 Hz, left 0 Hz.
- **The walking body alone veers at the start, by seed.** Drive (1, 1), no brain,
  seeds 0–5: sideways drift after 14 mm of walking was 2.6 mm left (seed 0), 2.4 mm
  right (seed 2) and under 0.5 mm for the rest. In seed 0 with food on the right the
  fly therefore passes 8.0 mm from the food and never enters a 7 mm cloud.

Closed-loop batches (balanced brain = balanced halves + same-side receptor ×1.4, cut
antennal lobe, receptor ×0.16, six vinegar channels; cloud 7 mm, edge 0.3 mm; dust at
1.0 s; taste on). Plans written before running: `runs/eon-style/q5/PLAN.md`,
`runs/eon-style/q6/PLAN.md`.

| Batch | Brain, dust | Runs | Ate the first food | Closest (mm) |
|---|---|---|---|---|
| q3 | Unbalanced, dust on left antenna; turn C | seeds 0–2 × both sides | 0 of 6 | 1.6–8.0 |
| q5 tuning | Balanced, dust both antennae; turn A, B, C | seed 0 × both sides × 3 | 1 of 6 (C, food left, 0.94) | 0.9–8.0 |
| q5 held out | as tuning, turn C only | seeds 1–3 × both sides | 0 of 6 | 1.9–6.0 |
| q6 | as q5 held out, plus grooming to the end (`--dust-constant`), 6 s | seeds 0–3 × both sides | 1 of 8 (seed 0, food left) | 0.9–8.0 |
| q7 | as q6, plus `--steer-lean 0.26` (hand-tuned, see below) | seeds 0–3 × both sides | 0 of 8 | 3.4–8.0 |

Turn settings: A = scale 50 Hz, smoothing 0.1 s; B = 30 Hz, 0.2 s; C = 20 Hz, 0.3 s. All
held-out runs entered the cloud edge (0.5–0.9 s) and got within 1.9–6.0 mm; 4 of 6
ended on the food's side (food left 3 of 3, food right 1 of 3).

Why they missed (q5 held out):

- **Few steering spikes, with a left lean.** Before the dust (first 1.0 s) the left and
  right steering neurons fired 5–10 and 2–4 spikes with the food on the left, and
  3–7 and 4–5 with it on the right. The side changes the balance by a few spikes per
  second, but with the food on the right the left side still fired as much or more,
  so the fly turned left in all six runs (visible in the follow videos).
- **The lean is not a fixed offset.** Same smell on both antennae, 0.5 s, seeds 0–7
  (`runs/olf-symmetric/`, `scripts/steering_lean.py`): lean (L − R)/(L + R) = 0.26 at
  50 Hz (left more in 7 of 8) but 0.02 at 100 Hz (2 of 8). By the rule written before
  the test, it was not subtracted.
- **Grooming flickered and never finished.** Touch neurons fired at 200 Hz × the dust
  left; the balanced brain stops grooming below about 150 Hz, so the fly alternated
  between grooming and walking for the rest of the run and 67–75% of the dust stayed.
  Batch q6 fires them at the full rate until the dust is gone (`--dust-constant`).
- **3 s is short.** At about 11 mm/s the fly crosses the cloud in about a second; a
  fly that overshoots has no time to come back. Batch q6 runs 6 s.

Batch q6 (`runs/eon-style/q6/`, follow videos of all 8 tiled in
`all-eight-batch3.mp4`): grooming now ran to the end in every run (0.7–1.2 s, all dust
cleared). The one run that ate is the same seed and side that ate in q5 tuning. The
longer runs did not help: with the food on the left the fly turned left toward it,
kept turning and looped away; with the food on the right it also turned left, away
from it. Steering spikes left/right were about 2:1 with food left (12/5, 31/15, 40/18,
23/11) and about 1.4:1 with food right (0/0, 12/9, 15/10, 16/11): smelling makes this
brain turn left, more so when the smell is on the left.

Batch q7 (`runs/eon-style/q7/`, plan in `PLAN.md`) subtracted the lean measured at
50 Hz with the same smell on both antennae (0.26), although the rule written for that
test said not to, as a hand-tuned patch. 0 of 8 ate, including the seed that ate in
q5 and q6. The paths straightened: food left ended on its side 3 of 4, food right 2 of
4, and no fly turned back toward the food. The turn toward food-left food in q6 was
mostly the lean itself; once it is removed, this brain's smell-side signal (a few
spikes per second at the cloud edge) is too small to steer to the food.

Across the five batches (q3, q5 tuning, q5 held out, q6, q7) the first food was eaten
in 2 of 34 runs, both seed 0 with the food on the left. Grooming (q6, q7: 16 of 16 runs, all dust cleared) and eating
(MN9 fires on the food) work; steering to the food by smell does not.

### Wind-guided search (2026-11-24/25, owner's choice after the Eon-style batches)

The brain could not steer to the food by smell, so the owner chose the behaviour path:
wind and a drifting odor plume, with turning done by a published walking-fly model.
The brain (when on) still receives smell, touch and taste, grooms and eats, but does not
steer.

| Part | Source |
|---|---|
| Wind and plume (`src/fly_reembodiment/plume.py`, `PuffPlume`) | Hand-set. Odor puffs released at the food (60/s, radius 0.4 mm), carried by wind (40 mm/s) from the first food toward the start, as in wind-tunnel tests where flies start downwind; a wandering crosswind (15 mm/s, 0.5 s) makes the plume meander; puffs spread (squared radius +30 mm²/s). Structure after the Farrell et al. 2002 filament model as implemented in PomPy; numbers not fitted to a measured plume |
| Walking model (`WindNavigator`) | Álvarez-Salvado et al. 2018 (eLife 7:e37815), transcribed from the authors' code (`navigation_model_vec.m`, github.com/nagellab/AlvarezSalvado_ElementaryTransformations) with their fitted parameters: adaptation and compression of odor, ON response (upwind turning, faster walking), OFF response after odor loss (more turning, slower walking), random turns, weak downwind bias. 50 Hz, the same 20 ms step as the simulation |
| Model to legs | Hand-made: the model's heading changes set a target heading; the heading error (full at 30°) sets FlyGym's left/right drive as in the other scenes; drive 0.43 at the model's 6 mm/s baseline (measured: body speed ≈ 14 mm/s × drive) |
| Viewer | `--wind` draws the puffs as yellow haze (each puff as opaque as its peak smell, so the haze is about as thick as the smell), a thin wind arrow beside the food, and the model's ON/OFF responses |

Before any body run, the model alone on a point fly (no body, 100 seeds, 6 s) reached
the food in about 30% of trials; varying the hand-set plume numbers (meander 8–25 mm/s,
spread 10–60 mm²/s, wind 20–80 mm/s) gave 23–31%, so the result does not hinge on them.
For scale: the paper's model reached the source (within 2 cm) in 66% of 500 trials in a
measured turbulent plume, real flies 56%.
Longer runs help the point fly only moderately (food left and right, 100 seeds each:
6 s 57 of 200, 12 s 71 of 200, 20 s 85 of 200): flies that lose the plume often
wander off.

**Body only (`runs/wind/body2/`, plan in `PLAN.md`, 16 runs, 6 s, seeds 0–7, food left
and right).** 5 of 16 ate (seed 0, 1, 5, 7 left; seed 4 right), 4 of them within 3 s,
as the point fly predicts (about 30%). Misses came within 1.5–8.2 mm; three passed
within 1.5–2.1 mm, outside the 1.3 mm reach. 12 of 16 ended on
the food's side. Food on the left was found more often (4 of 8 against 1 of 8; with the
uncorrected plume 4 of 8 against 2 of 8). Checked: the model alone is symmetric (point
fly, 200 seeds per side: 55 and 62), and the body walks straight within ±6° in 4 s and
turns equally fast both ways (53–57°/s), so this is most likely chance (16 runs per
side in total, 8 against 3, Fisher p = 0.14). Paths: `runs/wind/body2/paths.png`;
follow videos of seeds 0–3 tiled in `runs/wind/body2/all-eight-body.mp4`.

An earlier body-only batch (`runs/wind/body/`, 6 of 16) and 3 whole-brain runs
(`runs/wind/brain/`, interrupted when the PC restarted) used a plume with three
defects found by an independent code review (new puffs started up to 0.8 mm too far
downwind; per-puff random spread depended on the step size; wind mode accepted steps
that were not whole 20 ms samples). They are superseded by the batches above, which
rerun everything on the corrected plume.

**Whole brain (`runs/wind/brain2/`, plan in `PLAN.md`, 8 runs, 6 s, seeds 0–3, food left
and right).** Same wind, plume and walking model; the brain (balanced halves +
same-side receptor ×1.4, cut antennal lobe, receptor ×0.16, six vinegar channels) gets
smell from the plume at each antenna, dust on both antennae at 1.0 s and taste on the
food. 2 of 8 ate (seed 0 left at 3.18 s, seed 3 right at 3.68 s); one more came within
1.31 mm. All 8 groomed when dusted (from 1.1 s, for 1.1–1.2 s) and cleared all the dust;
the fly stands still while grooming, so it reaches the food later than without dust.
The feeding motor neuron MN9 fired only while the fly ate, or in the 20 ms step right
after (activity outlasting the taste input): 28 and 12 spikes, none otherwise.
7 of 8 ended on the food's side. The brain's steering neurons DNa01/DNa02
kept firing, more on the left in 7 of 8 runs whatever the food side (the left lean
described above), but they are not connected to the legs in this mode. Seeds 0–3 without
the brain ate in 2 of 8 as well. Paths of both settings:
[2026-11-25-wind-paths.png](results/2026-11-25-wind-paths.png); follow videos of all 8
tiled in `runs/wind/brain2/all-eight-brain.mp4`. Each run took 13–18 minutes.

So with wind, the Eon-style sequence (smell the plume, walk upwind, groom off the dust,
reach the food, eat) runs end to end with the whole brain sensing, grooming and eating,
in about one run in four (2 of 8 with the brain; 7 of 24 with and without). The steering is the published walking model's, not the
brain's.

### Brain steering, continued (2026-11-25, owner: "focus on fixing the brain")

Goal: the brain itself steers to the food. Each step pre-registered in a
`PLAN.md` before running, every run reported.

**1. Where the side signal travels (`runs/side-paths/`, `scripts/side_signal_paths.py`).**
With odor on one antenna, the side reaches the steering neurons through one chain:
receptor neurons (mostly DP1m) → CB0683 and the multi-channel relay M_l2PNl20 →
SIP022 → AOTU019 (inhibitory) → the opposite DNa02. CB0683 compares the two sides
(excited by same-side DP1m receptors, 329 and 286 synapses; inhibited by the
opposite ALBN1, 458 and 577; inputs in `runs/side-paths/confirm-cb0683-sip022.json`).
AOTU019 is the largest input to the opposite DNa02 (216 and 121 synapses,
`runs/side-paths/confirm.json`). The left AOTU019 fired 60.5 Hz with odor left against 19.8 Hz with odor
right. AOTU019 also takes visual (LC10) and central-complex (PFL3) input, so it is a
steering hub.

**2. Smaller, realistic differences (`runs/side-sweep/`, 96 trials).** Flies detect a
5% left/right difference in receptor spikes (Gaudry et al. 2013). Receptor rates
20–70 Hz × 5% and 10% differences: no rate works (p 0.20–1.0). CB0683 amplifies a 10%
difference well at 50–70 Hz, but SIP022 and AOTU019 carry only +0.02 to +0.07 of
contrast because M_l2PNl20, which gets both antennae and saturates near 100 Hz,
dominates SIP022. DNa02 fires only 1–6 Hz under odor on both sides (DNa01 7–10 Hz), so
a few spikes cannot show a small difference. (Step 11: the dilution is not what blocks
the side; with fresh seeds and paired trials a 10% difference does reach the steering.)

**3. Steering neurons lifted out of silence (`runs/side-dn/`, 96 trials).** Real DNa02
is active whenever the fly walks, and turning follows the left–right difference over its
whole range (Rayshubskiy et al., eLife 102230 v1). The model has no walking-state input,
so a hand-set background drive (400 or 250 Hz × 2 mV onto DNa01/DNa02) stands in for it.
A 10% difference then moves steering the right way (400 Hz: median 14.5 vs 1.0 spikes,
p = 0.045), but on top of a left lean, so both medians point left and the
pre-registered rule is not met; it is also the only one of four conditions under 0.05,
uncorrected, so it is weak evidence. 5% is not detected.

**4. Closed loop in the plume, the brain steers (`runs/brain-plume/`, 16 runs).** In the
wind plume the two antennae differ by 7% (median) while smelling, by more than 10% about
33% of the time (runs/wind/body2, 2,264 samples). Everything as the wind whole-brain batch, but the brain's DNa01/DNa02
steer the legs (turn setting C), with the 400 Hz background drive and a receptor coding
that keeps relative differences (150 Hz × c/(c + 0.2), hand-set). Control: both antennae
get the mean of the two (no side information), same seeds.

| | ate the first food | ended on the food's side |
|---|---|---|
| Brain steers, real left/right smell | 1 of 8 | 3 of 8 (all with food left) |
| Control, no side information | 0 of 8 | 4 of 8 (all with food left) |

The steering does not follow the smell: the correlation between the antennae's odor
difference and the left-minus-right steering spikes, per run at delays 0–500 ms, lies
between −0.12 and +0.22 (about +0.02 on average; about 300 samples per run, so no single
run is distinguishable from zero; the control has no odor difference by design). Both
groups share a left lean (left minus right spikes of the four steering neurons together:
8.6 Hz in the test, 9.0 Hz in the control; seeds 0–3 only, mostly chance in their
random input, step 9), and the paths curl left whatever the food side; the one fly that ate had its food
on the left. All 8 groomed when dusted. Paths of the four wind settings (seeds 0–3):
[2026-11-25-brain-plume-paths.png](results/2026-11-25-brain-plume-paths.png); follow
videos tiled in `runs/brain-plume/mosaic-brain-steers.mp4` and `mosaic-control.mp4`.

So far: in this model the left/right smell difference reaches the steering neurons only
through one diluted chain, and is too weak to steer against the model's own left lean.
With 8 runs per group, 1 of 8 against 0 of 8 says nothing either way; the evidence that
the brain does not steer by smell is the missing correlation. (Steps 12–13: with
this little signal against this much noise, a per-run correlation near 0.05 is expected
even from a working brain, so the missing correlation is weak evidence.)

**5. Wind felt by the antennae, short trials (`runs/side-wind/`, 48 trials).** Real flies
find plumes mainly by turning upwind while they smell (Álvarez-Salvado et al. 2018;
Matheson et al. 2022, abstract). Wind enters through Johnston's organ: frontal wind
excites zone E on both antennae, wind from behind zone C, side wind zone C on the windward
antenna and zone E on the other (Yorozu et al. 2009, Fig. 4, read; rates hand-set). Wind
from the left vs the right, 30 or 80 Hz, with and without odor: no condition passes the
rule (p 0.11–1.0). Exploratory: at 80 Hz with odor the left-right difference of DNa02
moves about 17 Hz toward the wind, through PS059 and PS013 rather than the smell chain,
in 5 of 6 seeds (without odor 4 of 6, but far smaller: mean 0.8 against 8.3 spikes), but about 8 spikes per 0.5 s trial against a
spread of about 10 is too small for six seeds to show.

**6. Receptor neurons shielded from brain input (`runs/side-clamp/`, 72 trials).** A
4% lower firing of the right DP1m receptors looked like brain inhibition suppressing
them. Removing all brain connections onto receptor neurons reproduced the earlier
trials spike for spike (all 138,639 neurons identical): in this model a forced receptor
spike always fires, so brain input could never suppress it; this could have been seen
before running. The 4% was chance in the random input, repeated because every batch uses
the same six seeds. Per seed, the left/right comparator (ALBN1, which
inhibit each other across the midline) follows whichever side's receptors happened to
fire more. With equal input the left won on these six seeds, but not on fresh seeds
(step 9): the comparator has no left advantage of its own.

**7. Closed loop, the brain steers with smell and wind sense (`runs/brain-windsense/`, 8
runs).** As step 4, plus the antennae feel the plume's local wind relative to the heading
(`--wind-sense 110`: zone E = 110 Hz × max(0, cos(bearing ∓ 45°)), zone C the negative
part; hand-set cosine). 1 of 8 ate (the same as without), 5 of 8 ended on the food's side
(3 without; with 8 runs neither difference means anything, and one of the 5 ended on
the midline), closest approach median 4.1 mm (6.4 without). The pre-registered test
(steering follows the wind direction in at least 7 of 8 runs) is not met: 6 of 8, p = 0.15,
correlations −0.08 to +0.11. Exploratory: the flies head upwind more (mean cosine to
upwind, median 0.70 against 0.54; 1 of 8 runs at or below zero, i.e. sideways, against
3 of 8), but paired by seed it is not consistent, and the food-right flies still drift
left (seeds 0–3). Paths:
[2026-11-25-brain-windsense-paths.png](results/2026-11-25-brain-windsense-paths.png);
videos in `runs/brain-windsense/mosaic-windsense.mp4`.

**8. The left lean removed at the readout (`runs/brain-windsense-lean/`, 8 runs).** As
step 7, but the decoder subtracts the lean measured in the step-4 controls (0.034 of the
summed steering spikes; this is outside the brain). The pre-registered test is met: the
steering follows the wind direction in 7 of 8 runs (one-sided p = 0.035, correlations −0.03 to
+0.18); heading to upwind median 0.79, all 8 positive. But 0 of 8 ate, and food-right
flies ended on the food's side in 2 of 4 (rule: 3 of 4). Paths:
[2026-11-25-brain-wind-lean-paths.png](results/2026-11-25-brain-wind-lean-paths.png);
videos in `runs/brain-windsense-lean/mosaic-wind-lean.mp4`. The lean was measured on the
same seeds 0–3, which step 9 shows matters.

**9. Where the left lean comes from, first attempt (`runs/lean-source/`; its "seed luck"
reading is corrected in step 13).** The model's only noise is
its random input, and Brian2 reuses the same random numbers for a seed even when the
rates differ, so every batch on seeds 0–3 (or 0–5) shared the same few noise patterns.
On fresh seeds the lean looked gone. Short trials, seeds 6–17: with odor on both antennae
7 left against 4 right (two-sided p = 0.55), without odor 6 against 6; the vinegar-receptor input
onto the left and right ALBN1 is identical after the balance (855.5 each). Closed loop,
step-4 control setup, seeds 4–7: pooled lean 0.013 (seeds 0–3: 0.034), 5 of 8 positive
(two-sided p = 0.73). These tests were too small to settle it: step 13 measures a real lean of about 10 Hz. These 8 fresh controls (no
side information) reached the food in 1 of 8 (1 of 16 with the step-4 controls): the
level to beat without side information. New batches use fresh seeds.

**10. Smell and wind sense on fresh seeds, no correction (`runs/brain-windsense-fresh/`,
8 runs).** As step 7, seeds 4–7. The pre-registered test is not met: 6 of 8 (one-sided p = 0.145,
correlations −0.05 to +0.09), so the 7 of 8 of step 8 did not repeat. Against the fresh
controls of step 9 (which lack both the wind sense and the smell side):

| seeds 4–7 | ate the first food | ended on the food's side | closest approach, median | heading to upwind, median cosine |
|---|---|---|---|---|
| Smell + wind sense | 0 of 8 | 6 of 8 (food right 3 of 4) | 4.9 mm | 0.80 |
| No side information, no wind sense | 1 of 8 | 4 of 8 (food right 1 of 4) | 7.6 mm | 0.61 |

Neither the distance (Mann-Whitney, one-sided p = 0.14) nor the heading (p = 0.19)
differs clearly. Most wind-sense flies walk upwind (6 of 8 with cosine above 0.6; seed 5
with food right walks downwind and curls left), and several end between the two foods.
3 of 4 food-right flies ended on the food's side (1 of 4 in the controls), which with 4
runs may be chance. The control batch ran about 50 minutes earlier on a slightly older
`scripts/watch_fly.py` (wind-sense options added since). Paths:
[2026-11-25-brain-wind-fresh-paths.png](results/2026-11-25-brain-wind-fresh-paths.png);
videos in `runs/brain-windsense-fresh/mosaic-wind-fresh.mp4`.

**11. Weakening the two-antennae relay (`runs/relay-diagnostic/`, 48 short trials).**
Diagnostic, owner 2026-11-25: multiply the relay M_l2PNl20 → SIP022 by 1, 0.5 or 0.
Steady 10% difference, fresh seeds 20–27, paired by seed (the same seed shares its random
input). Already unchanged, steering moves toward the stronger side in 7 of 8 seeds
(one-sided p = 0.035; 0.5: 8 of 8; 0: 7 of 8), and weakening the relay does not enlarge
the effect: removing it sharpens SIP022 and AOTU019 (contrast 0.06 → 0.31) but lowers
their rates, so less of it reaches DNa02. By the pre-set rule the closed-loop stage was
skipped. The dilution at SIP022 is not what blocks the side; the explanation given in
step 2 and to the owner on 2026-11-25 was wrong. Step 3's failure at 10% came from
reused seeds and a rule that needed both medians on opposite sides.

**12. The input the brain really gets while walking (`runs/replay-input/`, 16 replays).**
In the closed loop the two antennae's receptor rates differ by a median of 3–4% (the
Hill encoder halves relative odor differences near its midpoint), more than 10% in only
15–19% of 20 ms steps. The recorded receptor rates of the 8 step-4 runs were replayed
open loop, as recorded and mirrored, with the same fresh seed. The pre-registered test
(correlation of the rate difference with the steering difference at 200 ms) is not met:
5 of 8 (p = 0.36). Exploratory (delays chosen after looking, 8 runs, needs confirmation): the response is fast,
positive in 8 of 8 at 0 ms and 60 ms, gain about 1.4 Hz of steering per Hz of receptor
difference, so 1–3 Hz in the closed loop, against 10–18 Hz of random steering after the
decoder's 0.3 s smoothing.

**13. Lean, gain and noise measured precisely (`runs/side-gain-noise/`, 120 trials of 1 s,
24 fresh seeds).** Advised by a second agent's independent read (Fable, 2026-11-26). Mean
and 95% interval:

| | DNa01 + DNa02 | DNa02 alone |
|---|---|---|
| Lean with equal input | +9.7 Hz (4.1 to 15.4) | +6.0 Hz (1.4 to 10.5) |
| Gain at 4% difference | 1.8 Hz/Hz (0.9 to 2.7), 19 of 24 seeds | 1.6 (0.9 to 2.3) |
| Gain at 10% difference | 2.4 Hz/Hz (1.8 to 3.0), 23 of 24 seeds | 2.0 (1.4 to 2.5) |

The brain resolves a 4% difference, with no sign of a threshold (two points only). The lean is real; the "seed luck"
reading of step 9 came from too few trials. Per 20 ms step the closed-loop steering
noise is 71 Hz (DNa02 alone 51 Hz). A point-body surrogate of the closed loop with these
numbers (`runs/side-gain-noise/surrogate/`, crude, checked only against the controls)
predicts that the brain as it stands does not beat chance (eats 10–14% against 12%):
the lean (6–10 Hz) is larger than the smell signal (1–3 Hz).

**14. One-sided connections make the lean (`runs/lean-onesided/`, 72 trials).** Tracing
the 24 equal trials, SIP022, AOTU019 and DNa02 all fire more on the left (+6 to +7 Hz),
and at SIP022 about half of the left-minus-right input comes from input groups that exist
on one side only (for example CRE011 left → SIP022 left, 6 synapses, nothing on the right),
which the bilateral balance cannot equalize. Removing all such groups (5.4% of synapses,
`--drop-one-sided`) on the same seeds: the lean falls from +9.7 to +1.6 Hz (−3.3 to 6.5;
paired change −8.1, −14.4 to −1.8) and the 4% gain stays (2.35, 1.16 to 3.54). Both
pre-set conditions hold; a remaining lean up to about +6 Hz is not excluded. (Rows onto
cell types that exist on one side only are not removed.) Keeping this change in the brain model is the owner's decision.

**15. Closed loop with the one-sided connections removed (`runs/onesided-closed/`, 64 runs
of 6 s, fresh seeds 64–79, [figure](results/2026-11-26-onesided-paths.png)).** Each seed and
food side ran twice, with real antennae and with the two antennae swapped (each antenna
gets the other's smell, so a brain steering by smell should steer away). Pre-set test:
final sideways position toward the food, real greater than swapped, Wilcoxon one-sided
over 32 pairs, p < 0.05. **Not met:** median +4.0 vs −0.1 mm, real greater in 18 of 32,
p = 0.15. Secondary, uncorrected: closest approach 3.8 vs 5.5 mm (p = 0.015); ate the
first food 6 vs 3 of 32; ended on the food's side 20 vs 16; the per-run correlation of
odor difference with steering is positive in 18 vs 22 of 32, if anything stronger in the
swapped arm. After looking: both arms still end left of the start more often than not
(18 and 22 of 32), and 5 of the 6 real-arm meals had the food on the left. The surrogate
had given this design 76–87% power; the batch does not tell an absent effect from a
smaller one. An independent check reproduced every number from the raw runs.

**16. A faster brain simulator (`src/fly_reembodiment/brain/fast.py`, `--engine fast`,
`runs/fast-engine-check/`).** The same equations as the Brian2 model, compiled with numba,
updating only neurons that are away from rest. One Brian2 rule had to be copied exactly:
input that arrives while a neuron is refractory, or in the step it fires, is dropped. On a
1,539-neuron test network with fixed input it matches Brian2 spike for spike
(`tests/test_fast_brain.py`). On the whole brain, rerunning the 96 trials of steps 13–14 with
the same seeds (its own random numbers): per-neuron firing correlation 0.9997, total spikes
within 0.1%, and the three findings the next steps rest on come out the same (lean +7.4 Hz
with one-sided connections kept, −2.8 Hz with them removed, interval including 0; 4% gain
2.40 Hz/Hz). All pre-set criteria met. About 29 s per brain-second against about 130 s
(with the computer busy). Brian2 stays the reference; plans say which engine they use.

**Sight, wired as in a real fly (2026-11-26).** The three-band eye input of
2026-11-23 carries no food side, so each FlyWire photoreceptor now gets its own ommatidium
(`scripts/build_eye_map.py`, from neuron positions; the medulla's front-back axis is reversed
by the optic chiasm). Checking how the eye connects onward showed a sign error inherited
from the connectome's transmitter predictions: real photoreceptors release histamine, which
inhibits the lamina cells L1–L3 (Hardie 1989; Gengs et al. 2002), but the classifier knows
only six other transmitters (Eckstein et al. 2024), so 81% of R1–6 output synapses are
excitatory in the model. A sign-corrected encoder (`senses.py`, `lamina`) leaves the
photoreceptors silent and drives L1–L3 around a resting rate that rises for darker spots, as
real graded L cells do. Result (`runs/sight-lamina/`, `runs/sight-side/`, pre-registered,
16 seeds each, [what the eyes see](results/2026-11-26-eye-views.png)): with food seen
ahead-left or ahead-right, the steering neurons fire identically, spike for spike, with either
eye input, and so does every neuron outside the optic lobes; a brighter eye (three-band
input) gives the same. The signal dies two synapses in: L1–L3 fire about 20 Hz, Tm1/Tm2 2–4 Hz,
and the motion cells T4/T5, the ON cells Mi1, and all 8,038 visual projection neurons stay
silent. Real optic-lobe neurons are mostly graded and constantly active and pass signals
through sign inversions; the model's neurons are silent at rest and need about 7 mV of summed
input to fire, so these pathways carry nothing. In this brain model, sight cannot reach
behaviour through the connectome; a dedicated visual-system model would be needed for that.

**17. Stage 0 of the new order (2026-11-26/27, owner chose it after an outside review;
research doc "果蝇的感官、大脑与行为").** All pre-registered, fast engine.
- `runs/turn-replicate/`: the "turns toward the more-stimulated antenna" finding of step 15 did
  not replicate on fresh seeds (16 of 32 pairs, p = 0.15); sideways-toward-food leaned the
  right way again (secondary, p = 0.013). Gaudry et al. 2013 (full text) stimulated ONE antenna;
  its 5% is the brain-side input asymmetry, not a difference between the antennae.
- `runs/chain-tests/` (direct activation, shuffled-wiring control 0 Hz everywhere): LPLC2/LC4 →
  giant fiber, PFL3 → DNa02 (left PFL3 drives the right DNa02, 8/8), vinegar receptors → FB5AB,
  FB5AB → hDeltaC, sugar → MN9 and antennal touch → grooming carry; hDeltaC → PFL3/PFL2 and wind →
  compass inputs (PFN) do not. The edited closed-loop model loses vinegar → FB5AB entirely.
- `runs/steer-snr/`: a steady instead of random background on DNa01/DNa02 cut per-20 ms noise by
  19% (bar 30%); counting four neurons in 20 ms is the floor.
- `runs/dn-census/`: odor changes how wind side is carried by 25 descending types (1 expected by
  chance); DNa02 leans upwind by 5–6 Hz with or without odor (no odor gating in the steering
  neurons).
- `runs/bg-regime/`: a uniform background (median central rate 2 Hz) lets the eye's L1 → Mi1
  inhibition show (−2.1 Hz) but gives no compass persistence, does not connect hDeltaC → PFL3,
  and stops LC4 → giant fiber; not adopted, owner decides.
- `runs/cx-conjunction/`: driving the goal input (hDeltaC) and the whole compass (all EPG)
  together still leaves PFL3 silent; hDeltaC is not a main PFL3 input, and all-EPG drive
  also drives Delta7, whose inhibition cancels it. A fair test needs EPG grouped by heading.
So in this model the escape, steering-output, feeding and grooming pathways work; the central
complex's middle stage, which real flies use to turn smelled wind into upwind runs, does not.

**18. Foot taste, synapse fatigue and resting receptor firing (2026-11-27, owner: "find the
difference from the real fly and fix it the real way").** All pre-registered unless marked.
- Foot taste (`runs/leg-taste-screen/`): no leg taste type (LgAG1–9) reaches the feeding motor
  neuron MN9 (0 Hz each; labellar sugar +22 to +40 Hz). Real leg sugar neurons mostly end in
  the nerve cord (Thoma et al. 2016; Kohatsu et al. 2022), which FlyWire's brain lacks. So
  `--leg-taste` (a foot on the food patch drives that side's LgAG neurons and starts eating) is
  a labelled stand-in. Seed 134, 30 s (single run): it ate food 1 at 4.9 s by a foot, then
  found no more food ([video](results/2026-11-27-fly-foot-taste-30s.mp4), not in git).
- Synapse fatigue (`runs/al-depression/`, `scripts/al_depression_test.py`): measured
  receptor-to-relay short-term depression (Kazama & Wilson 2009: 72% release, 2.4 s recovery)
  plus measured 8 Hz resting receptor firing does NOT stop the source antennal lobe from
  igniting: relay neurons rest at 177–231 Hz with no odor (measured 1–5 Hz). The walking runs'
  cut lobe (×0.16) with the same 8 Hz resting firing passes all four relay checks: rests at
  0–1 Hz, graded like the measured DM1 curve, no spread to VA2, and one antenna's relay
  neurons rise 2.1× the other side's; in open loop DNa02 leans 8 Hz toward the smelled side.
- Resting receptor firing in the walking fly (`runs/spont-closed/`, `--orn-spontaneous 8`,
  10 s, seeds 500–507): primary rule not met. The smell-side-to-steering link rose in 6 of 8
  seeds, but its mean (r = 0.076, before 0.004) stayed under the 0.10 bar. Secondary: food 1
  eaten 5/8 with resting firing, 1/8 without (Fisher p = 0.12; not a planned test). After
  judging (exploratory): the runs that ate stayed in the smell 98–100% of the time and pointed
  13–36° off the food; the rest lost the smell. Distance walked was the same.
  [Paths](results/2026-11-27-resting-smell-paths.png).
- Confirmation (`runs/spont-confirm/`, 16 fresh seeds, eating food 1 as the primary rule): NOT
  met. Food 1 eaten 0/16 with resting firing, 1/16 without; pointing error 94° both; link r
  0.001 vs 0.033. The 5/8 above was chance: resting receptor firing makes the relay realistic
  but does not help the walking fly find food.

**19. The brain decides to eat; navigation centre and eyes (2026-11-28, owner's full plan with
defaults).** The loop is now built from parts with fixed contracts (ARCHITECTURE.md "Closed-loop
parts"); four helpers worked in parallel.
- Eating by the brain (`eating_rule = "brain"`): the labellum (FlyGym's resting proboscis tip)
  inside the food drives the labellar sugar (50 Hz) or bitter (40 Hz, UNVERIFIED) receptor
  neurons; eating starts only when the 24 proboscis motor neurons reach 3 spikes per 0.2 s
  (threshold fixed in open loop, `runs/feed-calibration`, 0 false alarms in 192 windows).
  Pre-registered closed-loop test (`runs/feed-closed/`, seeds 700-707, one food 3.5 mm ahead):
  NOT met. Sugar touched the mouth in 6 of 8 runs and was eaten in 1; bitter 0/8, plain 0/8. The
  fly walks straight over the food: the mouth is on it for 0.04-0.14 s.
- How long the brain needs (`runs/feed-timing/`, open loop, the loop's exact brain): sugar pulses
  of 0.24 s lead to an eat decision in 7 of 8, 0.4 s in 8 of 8, 0.12 s in 5 of 8. So the brain
  responds to sugar; it just needs about a quarter of a second.
- Real flies stop on sugar, through leg sweet neurons that project to the nerve cord (Thoma et
  al. 2016 Nat Commun 7:10678; from a search summary, UNVERIFIED in detail); the nerve cord is
  not in the data. Stand-in `leg_sugar_brake` (off by default): a foot on sugar slows walking to
  x0.15 until 0.5 s after the last foot leaves. Body-only check: the mouth then stays on the food
  0.50-0.70 s. Pre-registered test `runs/feed-brake/` (seeds 710-717; bitter and plain food brake
  too, so only the brain can refuse them): NOT met, because the mouth reached the food in only 3
  of 8 sugar runs (rule: 4). In those 3 the brain decided to eat every time, 0.12-0.18 s after
  contact; bitter and plain food were under the mouth longer (0.7-2.1 s, 3 runs each) and never
  eaten. In the other runs the fly came at the food from the side, a leg touched the edge, and it
  crept past with the mouth 1.4-2 mm away: smell steering did not turn it to the food.
- Larger replication judged on the runs where the mouth reached the food (`runs/feed-brake2/`,
  16 new seeds per food, rule written before running): MET. Sugar eaten in 11 of 11 contact
  runs, 0.06-0.36 s after the mouth touched it; bitter 0 of 11 and plain food 0 of 11, although
  they stayed under the mouth longer (mean 0.9 and 1.1 s), and the proboscis motor neurons did
  not fire once for them. Videos: `docs/results/2026-11-28-fly-brain-eats-sugar.mp4` and
  `-refuses-bitter.mp4` (quarter speed; not in git). Hand-made or stand-in here: the contact
  geometry, taste rates, the 0.2 s window and 3-spike threshold (from open-loop calibration), the
  0.4 s meal, the brake. The decision itself is the brain's. Not tested in the loop: sugar mixed
  with bitter (the brain lowered the response in open loop), hunger, and getting the mouth to
  the food (5 of 16 runs per food never reached it).
- Navigation centre (`docs/tracks/nav.md`): a compass ring of 16 heading groups found from the
  wiring alone, with left/right PFL3 offset by 138 degrees (the real fly: 135). All three
  pre-registered tests failed: a goal plus heading does not lift PFL3 above either alone, and
  odor or wind barely reach the compass (wind moves it by under 1 Hz). Exploratory: PFL3's part
  of the DNa02 steering difference follows sin(heading - goal) in 8/8 seeds. Cause found: every
  model neuron is silent at rest and weak pathways never reach threshold.
  In the walking fly (`navigation_cx`, stand-ins: heading from the body, goal = upwind while a
  smell-driven fan-shaped-body neuron fires): the sign check narrowly missed its pre-set bar
  (6/8, needed 7; the chosen sign beat the reverse in 8/8 pairs), and the 10 s plume test
  failed: no arm ate, and the compass arm got no closer to the food than the current steering
  (0/8 seeds better). Exploratory: it points upwind better (yaw error 50 vs 80 degrees) and walks
  faster, but so does the same arm with PFL3 silenced (35 degrees), so the gain is not the
  compass's. The smell gate is all-or-nothing (open 99.6% of the time). `docs/tracks/nav.md`.
- Eyes through FlyVis (`docs/tracks/vision.md`): FlyVis (a trained model of the fly's optic
  lobe) turns the FlyGym eye images into activity of 44 optic-lobe cell types, mapped to 51,471
  FlyWire neurons. Pre-registered looming test failed: the giant fiber fires as much for a
  static disk as for a looming one and is not carried by LPLC2/LC4; it fired about 107 Hz on a
  grey screen. Diagnosis: the rate map used each cell type's average grey activity as rest, so
  column-to-column differences became spurious firing. With each column's own rest the grey screen
  is silent (0 Hz). Rerun on new seeds (`runs/vision-v2/`): fails one rule of six. The response now
  needs the real wiring (shuffled wiring about 0) and LC4, but the giant fiber fires most for a
  dark disk that appears all at once (26 spikes) and least for a looming one (2.4); LPLC2, the
  looming detector, stays nearly silent.

Where this leaves the brain path: the brain does carry the smell side to the steering
neurons, even for a 4% difference, and fast. What keeps it from steering in the closed
loop is a real left lean larger than that signal, which comes mostly from one-sided
connections, and random steering noise several times larger than the signal. Removing the
one-sided connections removes most of the lean in short trials, but in the closed loop the
brain still does not pass the pre-set test of steering toward the food (step 15).

**20. A movable proboscis driven by the brain (2026-11-28; research document gap 11).** The body
had no mouthparts that could move. `proboscis = true` (opt-in, needs `eating_rule = "brain"`) adds
two hinge joints to the FlyGym body, head to rostrum and rostrum to haustellum
(`src/fly_reembodiment/proboscis.py`). Sizes of the extension swing come from the flybody model's
joint ranges (read from `fruitfly.xml` and `joints.yaml`: rostrum 1.24 rad, haustellum 1.59 rad;
the retracted pose is the spring rest). The signs were found in the FlyGym model by sweeping the
joints: full extension drops the labellum tip by about 0.28 mm and moves it about 0.13 mm forward,
to 0.46 mm above the ground. (Hinge fix, 2026-11-28: the haustellum hinge was at a corner where the
two meshes only touch, so at high extension the labellum looked detached; it was moved 0.125 model
units into the overlap of the two meshes, where they stay joined over the whole swing. This
shortened the reach from 0.44 mm drop and 0.20 mm forward; the two pre-registered tests below were
run with the earlier hinge. The first was rerun with the fixed hinge on new seeds
(`runs/feed-proboscis3/PLAN.md`, seeds 780-795): primary NOT MET again, 5 of 16 sugar runs without
contact and sugar eaten in 8 of 11 contact runs; bitter and plain never eaten, proboscis out only for sugar.) The 24 proboscis motor neurons drive one extension channel (spike
rate, full at 40 spikes/s, lag 0.15 s up and 0.20 s down: hand-set, no measured timing found);
retraction is the spring. The muscle each of the 24 neurons drives is not known (McKellar et al.
2020 eLife name mn9 as rostrum protractor, mn4 haustellum extensor, mn1 retractor, mn2, mn3, mn6,
mn7; no table from FlyWire cell types to these names was found), so protractors and retractors
cannot be told apart: UNVERIFIED simplification. Taste contact now uses the real labellum tip (the
haustellum mesh's far end, 0.34 mm in front of the hinge point used before) and requires the tip to
be within 0.7 mm of the ground (hand-set).
- Pre-registered test `runs/feed-proboscis/` (seeds 740-755, scene and brake of feed-brake2): NOT
  met, one rule of six. Sugar contact in 10 of 16 runs (6 missed; before 5), sugar eaten in 10 of
  10 contacts, bitter 0 of 10, plain 0 of 10, extension 0.65-0.94 in all meals and 0.00 in every
  bitter and plain run. A control with a frozen proboscis gave the same 10 contacts: the proboscis
  extends only after the brain tasted sugar, so it cannot lengthen the reach for the first touch.
  Afterwards: in all 6 misses the feet stood on the sugar for about 2.7 s while the tip stayed
  0.16-0.42 mm outside the patch edge.
- Pre-registered follow-up `runs/feed-proboscis2/` (new seeds 760-775): a foot on sugar extends the
  proboscis (stand-in: leg sweet neurons reach the proboscis through the nerve cord, which the brain
  data lack; Thoma et al. 2016, from a search summary, UNVERIFIED; level 1.0 and hold 0.5 s
  hand-made, `proboscis_leg_extension`). MET (six rules of six): sugar contact in 14 of 16 (2
  missed), eaten in 12 of 14 (the two others touched for 0.08 and 0.12 s), bitter 0 of 14, plain 0
  of 14, the brain's extension 0.78-0.94 in all meals, 0.00 in bitter and plain runs. In 10 of the
  14 contacts the stand-in was already on at the first touch, so most of the gain over the first
  test is the stand-in's. Different seeds, so not a paired comparison.
- Video: `runs/feed-proboscis/sugar740_closeup.mp4` (close-up of the tip, quarter speed) and
  `sugar740_overview.mp4` (the standard watch_fly video), same run as the first test's sugar seed
  740 (brain-driven extension 0.82, no stand-in). Not in git.

## Limitations

- One fly, one odor pair. Three seeds per condition, except the sight test (13 runs
  per food side with all senses, 8 with smell only).
- The encoder, decoder, walking speed and odor field are hand-made. In the food scene
  the two antennae (about 0.215 mm apart) differ by about 1–2% at the 12.5 mm start
  distance, far less than the fully one-sided test.
- Every model neuron shares one set of parameters, with no noise source besides the
  Poisson input, no adaptation and no size compensation; transmitter signs are
  predictions.
- The 40% release factor comes from DM6/DM1 physiology in one study and is applied
  to all ORN types.
- The calibrated antennal lobe rests on one receptor factor (0.16) fitted to one
  glomerulus's measured relay curve and, in the measured variant, one fitted feedback
  factor. It has no gap junctions, no short-term depression and nearly silent local
  neurons. All six vinegar channels are driven at the same rate.
- Wind-guided search: the plume is hand-set, not a measured one; the walking model
  was fitted to flies in a 30 cm wind tunnel and is used here in a 12 mm arena
  with its published speeds; the model-to-legs rule is hand-made.

## Next steps (not done; options, not decisions)

The diagnostics of 2026-11-24 (above) show the side signal is lost in the antennal
lobe, which switches fully on, and that with a realistic antennal lobe the odor does
not reach the steering neurons at all. Options:

1. **Brain path (research, outcome uncertain).** Replace the diagnostic cut with
   feedback strengths grounded in measurements (for example short-term depression at
   these synapses, measured lateral excitation between channels), recorded as a named
   variant. Then trace where the odor signal stops on its way to DNa01/DNa02, repeat
   the one-sided test, and only then the closed loop.
2. **Behaviour path — done 2026-11-25** (wind-guided search, above): 5 of 16 runs
   without the brain and 2 of 8 with it reach the food in 6 s. Longer runs would help somewhat (point fly without a
   body: 29% at 6 s, 36% at 12 s, 43% at 20 s). The brain still does not steer.
3. Second animal (BANC). It would use the same kind of model with one synapse
   strength, so on its own it is unlikely to fix the switch.
