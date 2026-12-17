# Brain-steered food finding benchmark

Registered December 1, 2026, before running the confirmation conditions. Seeds 1800–1803
are for diagnostics. Their results can guide changes and do not count in confirmation.

## Confirmation

- Use seeds 1900–1911 and the three matched arms in `scripts/brain_food_benchmark.py`.
  The six spawn headings are −120°, −90°, −60°, +60°, +90°, and +120° relative to
  upwind. Each is tested with sugar on both sides of the upwind axis. The sugar is
  12 mm upwind and has a crosswind offset of 1.5 or 3 mm. Wind blows toward −X
  independently of the food position. The sugar radius is 1.5 mm.
- Run every arm for 30 simulated seconds at the same 20 ms sampling interval. Within
  a seed the arena, plume generator, body and brain configuration are matched. The
  last patch stays in the arena after a meal so early finds get the same trace length.
  The odor-blind arm silences both antennae's odor inputs and keeps wind sensing. The
  disconnected arm runs the same neural decoder and zeros its steering output before
  the legs receive it.
- The controller can use antenna signals and proprioception. The patch coordinates
  determine odor generation, physical contact, and scoring. They cannot enter the
  navigation or motor mapping. The existing odor-loss search uses the compass and
  PFL3 stimulus path. Any direct search turn from the adapter to the legs is
  disallowed in all three arms. Disclose reduced models and their parameters.
- A find requires a foot inside the radius and at ground height at each of two
  consecutive samples. Report first contact time for every trial. Report verified
  mouth-contact meals separately using the existing continuous-contact scorer.
- Require finds in at least 9 of 12 active runs and a one-sided exact paired
  binomial p-value below 0.05 against each control, based on discordant pairs.
  Both comparisons must pass. Report both pairs of discordant counts.
- Freeze the active controller before the first confirmation run. Score every seed,
  retaining misses. Record crashes or incomplete traces and rerun the same seed and
  arm with the frozen settings. Treat the confirmation as pending until every
  trace is complete. Require one code fingerprint across all confirmation traces.
  Changes developed after examining confirmation results need a new set of seeds.

## Pilot diagnostics

The legacy mapping drove the inner side backward for large DNa requests. FlyGym
switches the frequency sign of that side's three oscillators upon reversing it.
Replaying the same first three seconds of stored commands in an empty arena
showed higher cumulative yaw when excess inner-side reduction moved to the outer
side without reversing the gait. The left-turn replay went from 36.86° to 143.12°
and the right-turn replay went from 28.17° to 153.54°. The handoff records the raw
traces and live pilots. This evaluates the body translation of a neural command.

The optional `forward_only_turns` mapping keeps the sign of the measured
DNa-derived drive difference and clips at the body's existing drive limit.
Both the active and odor-blind arms use this mapping on their respective live
neural outputs. The steering-disconnected arm supplies zero steering.

In the two 60° development starts, both legacy runs missed in eight seconds.
The new mapping gave foot contact at 5.62 s and 3.06 s. Disconnecting neural
steering at the first of those starts gave no contact in the same eight-second
window, with a closest antenna distance of 11.35 mm. These development seeds
are excluded from the confirmation.

The optional PFL2 diagnostic adds a population input to the existing compass
adapter. It combines its existing odor and search goal with a head-direction
component shifted by 180°, as in Westeinde et al. Eq. 9. It uses the adapter's
existing sigmoid and rate scale. The added input is the positive increment over
the heading-only population rate, applied uniformly to the 12 annotated PFL2
neurons. This is an explicit modeling assumption. FlyWire v783 contains the
PFL2→DNa03→DNa02 pathway described by the paper. The legs still get their yaw
command from the live DNa readout. [Westeinde et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC10881397/)

## Frozen controller

The confirmation uses the forward-only motor mapping and the optional PFL2
population input. Registration records the executable source fingerprint and
the 36 configurations. The initial angle to sugar ranges from 45.96° to 127.13°
in absolute value. Each start has the same geometry across arms.

```mermaid
flowchart LR
  World[Odor plume and wind] --> Senses[Antenna stimulus]
  Senses --> Inputs[Live olfactory and wind neuron rates]
  Inputs --> Compass[Compass adapter]
  Body[FlyGym body] -->|Yaw proprioception| Compass
  Compass --> CX[PFL2 and PFL3 stimulus]
  CX --> Brain[Live FlyWire descending output]
  Brain --> Motor[Measured DNa yaw decoder and leg allocation]
  Motor --> Body
```

The stepping and bilateral allocation belong to the body adapter. The compass
uses sensed wind, olfactory neural rates, and yaw proprioception. The walking-state
background is the same disclosed synthetic input in all arms. The confirmation
tests the modeled closed loop with these assumptions.

## Completed wide-heading pilots

| Seed | Start yaw | Motor correction | Motor correction with PFL2 |
| --- | ---: | --- | --- |
| 1802 | −105° | Missed in 15 s | First foot contact at 2.82 s |
| 1803 | +105° | Missed in 15 s | First foot contact at 4.00 s |

The odor-blind PFL2 pilot for seed 1802 missed in the same 15-second window.
Neither PFL2 pilot produced a verified meal. These pilots motivated selecting
the candidate and are excluded from its confirmation score.

## Completed confirmation

All 36 traces completed at the registered 30-second duration and source revision.
The live-brain arm found sugar in 6 of 12 starts. Odor-blind found sugar in 2 of 12,
and steering-disconnected found sugar in 0 of 12. Three live trials verified
mouth contact. Neither control verified a meal.

| Matched control | Finds only with live brain | Finds only in control | One-sided exact p |
| --- | ---: | ---: | ---: |
| Odor-blind | 4 | 0 | 0.0625 |
| Steering-disconnected | 6 | 0 | 0.015625 |

The steering comparison met the 0.05 cutoff. The odor comparison and the
required 9-of-12 live finding rate fell short. The close of the frozen benchmark
therefore records a failed reliability criterion. Per-seed records and the
machine-readable summary are in `runs/brain-find-no-oracle/holdout/forward-only/pfl2/`.

## Independent retest with odor-loss memory

The retest uses seeds 21000–21011. Initial headings were 46.0°–127.1° from the
sugar and the absolute wind direction rotated across starts. Each run has a
30-second limit. A find requires two consecutive samples with a grounded foot
on the sugar. Sustained mouth contact is counted separately.

This candidate estimates which side it recently walked toward using compass
heading and its own walking command. When the measured olfactory signal drops,
it can request a short crosswind return through the modeled central complex.
The live DNa readout supplies the turning command. The controller receives
no target coordinates. The reflected gait changes how the body carries out
turns with backward steps.

All 36 runs completed the full 30 seconds. The live arm found sugar in **10 of
12 starts**. The median time among finds was 5.30 seconds. Seeds 21000 and
21008 missed. Two live trials met the verified mouth-contact criterion.

| Condition | Finds | Trials with verified mouth contact | One-sided exact p against live |
| --- | ---: | ---: | ---: |
| Smell and live brain steering | 10/12 | 2/12 | — |
| Odor-blind | 0/12 | 0/12 | 0.0009765625 |
| Brain steering disconnected | 0/12 | 0/12 | 0.0009765625 |

Each comparison had ten live-only finds and zero control-only finds. The
candidate passed the preregistered criterion of at least nine live finds and
an exact paired p-value below 0.05 against each control. This supports
repeatable odor-guided finding with live brain steering in the tested
simulation and layouts. Feeding was less frequent than finding.

The registration, all per-start results, and the startup-pose audit are under
`runs/brain-find-no-oracle/return-confirmation/`. The test plan records the
executable fingerprints and explains the deterministic startup replay for the
trial whose first saved yaw had already changed after a 20 ms physics step.

The normal project runner now supports the tested behavior through the
`reflected_stride_turns` option and `cx_model.plume_return`. The headless
`run_food_seeking` entry point reproduced all 110 samples of the first 2.2
seconds of active seed 21003. That exact match includes 57 samples of backward
drive, 28 samples with a plume-return goal, and the live brain and body state.
For a live-arm run, take a configuration from the published registration and
set `reflected_stride_turns` to `true` to select the integrated gait.
The benchmark's `repeat` command loads a registered configuration and applies
its specified intervention. The first 110 samples of steering-disconnected
seed 21003 also matched the archived run field for field.

```text
uv run --frozen python scripts/brain_food_benchmark.py repeat --registration docs/results/brain-food-retest-2026-12-02/frozen-protocol.json --arm no-yaw --seed 21003 --output runs/repeated-no-yaw-21003
```

[Frozen retest registration](../results/brain-food-retest-2026-12-02/frozen-protocol.json)
· [All scored trials](../results/brain-food-retest-2026-12-02/final-summary.json)
· [Startup-pose audit](../results/brain-food-retest-2026-12-02/startup-pose-audit.json)

## Feeding follow-up

The finding retest had ten trials with sustained foot contact and two with a
verified meal. Of the eight foot-contact trials that missed the feeding
criterion, five had brief mouth contact and three had none. In seed 21010 the
fly extended its proboscis and lowered its body, but the tip stayed at least
0.66 mm outside the sugar edge when low enough to feed.

The opt-in feeding approach uses the locations where the feet actually taste
sugar. It averages those samples, converts the remembered point to a bearing
using the body's own pose, and gives that bearing to the existing PFL model.
The live descending-neuron readout continues to supply yaw. The model tapers
forward drive as the mouth approaches the remembered point and holds the
feeding posture upon actual labellar sugar contact. These are modeled
sensorimotor rules, with ideal self-motion and a geometric mouth reach.
The fly retains the existing labellar receptor and proboscis motor-neuron
feeding circuit. Loss of labellar sugar contact cancels the meal, and the
runtime credits completed meals only.

Two development reruns preserved the original brain and body trajectory up to
the first tarsal sugar contact. Each previously missed the meal criterion and
each produced a verified first meal with the new approach.

| Seed | First foot contact | Feeding trigger | First verified meal | Furthest tip sample from center during meal | Highest tip sample |
| --- | ---: | ---: | ---: | ---: | ---: |
| 21002 | 4.72 s | 7.42 s | 7.44 s | 1.391 mm | 0.009 mm |
| 21010 | 16.64 s | 17.90 s | 17.92 s | 1.458 mm | 0.011 mm |

Each meal includes 20 contact samples. [Development sample audit](../results/brain-feeding-2026-12-02/development-meals.json)

The stricter runtime reproduced the 7.44 s meal in 21002 and converted a
third earlier miss, seed 21001. Its first verified meal began at 9.16 s,
with the tip no farther than 1.369 mm from the patch center and no higher than
0.007 mm. The trajectory also matched the earlier run until foot contact.

In the 21002 taste-disconnection control, the stance and contact sensor were
preserved and only the labellar sugar-receptor input was removed. The control
and reference had the same first 363 poses and spike records before mouth
contact. Each had 87 physical mouth-contact samples. The control recorded zero
feeding-readout spikes and zero verified meals. The reference recorded three
complete meals. [Taste-disconnection audit](../results/brain-feeding-2026-12-02/labellar-taste-control.json)

Use a new block of seeds, 22000–22011, to confirm feeding under the same
30 s trial duration, arena range and matched interventions as the finding
retest. Register the exact settings and source fingerprint before any of those
trials. An active trial succeeds when the brain starts at least one meal and
the labellum stays in the 1.5 mm sugar patch at a height of at most 0.06 mm for
all twenty 20 ms samples of its 0.4 s feeding interval. Require at least 9 of
12 active trials to meet that rule and a one-sided exact paired p-value below
0.05 versus each of the odor-blind and yaw-output-disconnected arms. Foot
contacts remain diagnostic. The model measures the feeding interval and its
contact geometry. It does not simulate the volume of sugar taken up.

Run the active arm first. If four completed active trials miss the criterion,
the required nine meals are unreachable and the candidate fails without
running the controls. A positive verdict requires every registered trial.
Use `feeding-summary --registration ... --runs ...` to score this endpoint.
[Frozen feeding protocol](../results/brain-feeding-2026-12-02/frozen-protocol.json)

An offscreen replay of the first meal in fresh seed 22002 reproduced all 325
body poses through the meal. The average of the 74 independently measured
tarsi that had tasted sugar reproduced the navigation waypoint within
4 × 10⁻¹⁵ mm. The labellum tip reached the patch at feeding height for all 20
samples of the meal. [First fresh meal replay audit](../results/brain-feeding-2026-12-02/first-fresh-meal-audit.json)

### Feeding confirmation results

All 36 registered trials completed for the full 30 simulated seconds. Every
trace had 1,500 samples and the same source fingerprint. The active arm
passed the registered count and both paired comparisons.

| Condition | Trials with a verified meal | Pairs favoring active | Pairs favoring control | One-sided exact paired p |
| --- | ---: | ---: | ---: | ---: |
| Active | 10/12 | — | — | — |
| Odor blind | 2/12 | 8 | 0 | 0.00390625 |
| Steering output disconnected | 0/12 | 10 | 0 | 0.0009765625 |

Each of the ten active flies that reached sugar with a foot also fed. First
verified meals started between 4.24 and 18.30 s, with a median of 8.25 s. The
median delay from first foot contact to a verified meal was 1.92 s. Active
seeds 22001 and 22008 missed the patch entirely. The odor-blind successes
were seeds 22009 and 22011, which also succeeded in the active arm. Both
odor-blind trials had zero odor input throughout their traces.
[All scored trials and verified meal onsets](../results/brain-feeding-2026-12-02/final-summary.json)

### Finite servings and replay displays

Use `food_meals_per_patch` in a physical-feeding configuration to set the
size of each serving in verified feeding intervals. For example, `4` requires
four uninterrupted 0.4 s bouts. An interrupted bout leaves the balance alone.
The patch keeps its contact footprint as the serving thins. At zero, the
patch stops supplying mouth and foot taste and emitting new odor puffs.
After the last serving, its remaining puffs disperse and the run continues
to its time limit. The archived benchmark retains its registered open-ended patch.

For sequential servings, list their positions in order in `foods_mm`. Only
the current patch provides sugar and releases odor. When its last verified
bout ends, the next listed patch and its odor plume replace the depleted
patch on the next coupling sample. A single-position list yields one serving.

The `brain` layout in `scripts/watch_fly.py` shows recorded whole-brain spikes
and both compound-eye views when available. On a smell-only trial, the eye
pane is labeled **Replay view** because it shows the reconstructed view from
the fly's eyes. The video reads the serving balance from the simulation trace.

The three original 30-second replays each used one serving of four verified bouts. Seed
22004 finished at 5.90 s, 22010 at 11.00 s, and 22006 at 19.96 s. All three
traces showed zero sugar contact and zero feeding after depletion.

A separate 30-second demonstration repeated seed 22004 with a second
serving at `[-19, 8]` mm. The fly depleted the first serving and the second
appeared at full size at 5.90 s. The fly passed within 2.19 mm of the second
serving with its antennae. It made no foot contact and the second serving
remained full at the end of the trial.

### Repeated-feeding validation

The one-sample odor-loss bug is covered by a regression that presents a
loss before enough lateral motion can be measured and checks that the next
sample can still trigger recovery. Pending losses expire when the recent
track ages out, or clear when odor returns.

On the previous seed 22004 miss, the fixed controller reproduced the first
519 samples. At 10.38 s it requested the first recovery turn. The fly
touched the second serving with a foot at 11.10 s and finished it at 16.70 s,
with four verified bouts at each serving. This was a matched diagnostic on
the known failure layout.

The repeated-feeding study uses two four-bout servings in each 30-second
trial. Both must be depleted through verified brain-triggered mouth contact.
The arena generator draws a mean wind direction, first-patch offset, and
second-patch offset before running the fly. The first source is 10–13 mm
upwind of the starting origin. The second is another 7–10 mm upstream, with
an independent crosswind offset of up to 2.5 mm. The initial body heading is
45–135° from the first patch's bearing. These results apply to this arena
family and the specified trial duration.

The registered confirmation rule is at least 9 of 12 active trials with
both servings depleted and a one-sided paired exact p-value below 0.05
against each matched control, odor blindness and disconnected neural yaw.
All three conditions use the same layout and random seed within a pair.
Development trials and the earlier miss are excluded. Record three
preselected active confirmation layouts, in ascending seed order, and
report the outcome for every trial alongside the replays.

For native confirmation with live pharyngeal transport, run
`python scripts/analyze_pharyngeal_transport.py --audit-confirmation REGISTRATION RUN_ROOT`.
It checks the original registered result and independently audits
physical ingestion. For each qualifying bout, the fly must swallow
liquid drawn from the serving it is contacting. All four bouts on each
serving need that evidence. The audit applies the registered 9-of-12
and paired significance criteria to these physical outcomes as well.
Incomplete control data or invalid transport records supply no pass
decision. The registered score and trial settings retain their original
definitions.

#### Confirmation results

These scores describe the legacy hybrid controller. A subsequent independent audit verified the
recorded mouth contact and neural firing. It also found that Python chose search headings, used
exact body and foot coordinates for the final approach, commanded the feeding posture, and reset
navigation state when each serving was depleted. The scores measure the performance of that
hybrid controller.

All 36 trials completed their 30-second traces under the frozen protocol.

| Condition | Both servings finished | Active-only wins | Control-only wins | One-sided paired exact p |
| --- | ---: | ---: | ---: | ---: |
| Active | 9/12 | — | — | — |
| Odor blind | 3/12 | 6 | 0 | 0.015625 |
| Neural yaw disconnected | 0/12 | 9 | 0 | 0.001953125 |

The active arm met the registered pass rule. Its successful trials finished
the second serving between 12.00 and 23.92 s, with a median of 14.14 s.
One of the three active misses finished the first serving. The other two
made no foot contact with the first patch. The measured starting headings
were 49.01–132.51° from the first serving's bearing.

The trace audit checked all 54,000 samples. The recorded walking drive
followed the logged motor command, local feeding guidance updated only on
foot contact, and turns matched the neural yaw readout to its logged
precision. Both odor inputs were zero throughout the odor-blind trials.
Left and right drive were equal throughout the disconnected-yaw trials.

The preselected replay seeds are 23100, 23101, and 23102. They show one
serving finished, both servings finished, and no servings finished,
respectively. The spike maps and body paths come from the same trials as
the scores. The compound-eye display is a reconstructed replay view.
[Frozen protocol](../results/brain-sequential-feeding-2026-12-03/frozen-protocol.json)
· [Per-trial scores and paired comparisons](../results/brain-sequential-feeding-2026-12-03/final-summary.json)

#### Native neural controller development

`configs/food_neural.toml` enables `neural_control`. The arena computes odor concentration,
relative wind, and whether contact reaches the tarsi or labellum. The neural network receives
receptor stimuli using the pinned sensory bindings. Native validation restricts configurable
speed readouts to identified walking-command populations. The live outputs supply forward
drive, yaw and proboscis extension. Turning and walking use the existing physics and leg
controller. The food scorer
requires sustained mouth contact and a current feeding readout for every credited interval.
The legs follow motor output during scoring. Depleting a serving changes the food and its emitter
while preserving the neural state, decoder history and airborne odor puffs.

The experimental `connectome = "malecns-v1.0"` binding uses the published v1.0 annotations,
connection weights and transmitter consensus. The loader checks the original Feather file
hashes. Leg contact stimulates only the contacted leg's LgLG4 and LgAG2 receptors, using
root side and entry nerve to assign each group. LgAG2 is the putative ascending sweet
population matched to Gr61a anatomy. Labellar sugar uses LB3b/LB3c, and bitter uses LB1a–d.
The extension decoder reads MN9, MN4a and MN6, and the feeding scorer reads the pharyngeal
pump motor neurons MN11D/V. The FlyWire branch resolves these same groups through the v1.0
cross-references. CB0700 and CB0708 supply the pump readout. CB0701, CB0845 and CB0858
supply extension. Proboscis extension alone cannot produce a credited bout. The signed-count
LIF model uses documented transmitter-sign
assumptions and omits edges whose fast sign is unspecified. These are development bindings.
[MaleCNS release](https://male-cns.janelia.org/download/) · [Taste circuits](https://doi.org/10.1016/j.cell.2026.08.016)

Use `sequential-freeze --native-settings configs/food_neural.toml --registration PATH` in
`scripts/brain_food_benchmark.py` to register the native controller on disjoint seeds. The
native scorer checks that each applied command matches the preceding neural command, that
actuator requests match the decoder, and that each feeding interval has the reconstructed
pump signal from recorded neuron spikes and mouth contact. `repeat --dataset DIRECTORY` selects
the checked MaleCNS source files when the registered configuration selects that model.

#### Native controller diagnostics

In the four 12-second uncalibrated FlyWire trials at seeds 24000 and 24001, the two live and
two odor-blind flies all missed the first patch. Each walked 82–84 mm while turning left
through a net 32.6–34.0 radians. None reached tarsal or mouth contact. The separate antenna
assay showed 51.25 Hz left DNa02 and 0 Hz right DNa02 in clean air. Mirroring the smell
did not switch the dominant side.

The existing bilateral balance, measured antennal-lobe weights, gap-junction model
(`al_gap_total = 4.0`) and receptor input clamp restored an odor-dependent response in a
second antenna assay. Measured DNa02 rates were 0/0 Hz in air, 7.5/0 Hz for left-only odor,
and 0/8.75 Hz for right-only odor. This calibrates the sensory-to-turning pathway under
isolated inputs. The calibrated development runs use seeds 24002 and 24003, matched
odor-blind controls, and the annotated forward-walking readouts P9, oDN1, and BDN2.
[Descending neuron locomotion experiments](https://pmc.ncbi.nlm.nih.gov/articles/PMC11446846/)

All four calibrated runs completed 12 seconds. The live flies walked farther than their
odor-blind matches. All four missed the first patch, with zero foot contact and zero meals.

| Seed | Arm | Path length (mm) | Closest antenna distance to the patch center (mm) |
| --- | --- | ---: | ---: |
| 24002 | Live | 10.71 | 12.57 |
| 24002 | Odor-blind | 1.27 | 12.57 |
| 24003 | Live | 10.75 | 9.40 |
| 24003 | Odor-blind | 1.19 | 10.38 |

A four-pulse antenna assay tested the calibrated FlyWire response to opposed wind directions,
with a matched wind-only condition. DNa02 responded to odor pulses, but the monitored PFNa,
PFNv, EPG, hDeltaC, hDeltaK, PFGs, PFL2 and PFL3 populations produced no spikes during or
after any condition. The present receptor and LIF setup leaves those navigation circuits
quiescent under this odor-and-wind stimulus. In isolated wind-and-odor experiments on real
flies, fan-shaped-body activity can help maintain upwind orientation during odor gaps.
[Olfactory navigation and working-memory experiments](https://pmc.ncbi.nlm.nih.gov/articles/PMC13518903/)

In the MaleCNS model, a 50 Hz stimulus to left-front leg sweet receptors generated 20
ascending relay spikes and zero extension and pump spikes. The mirrored right-front
stimulus generated four relay spikes, with extension and pump still silent. Labellar
sugar generated 42 extension spikes and zero MN11D/V spikes. Dividing the signed synaptic
weights by the published 1.43 density factor reduced that extension response to four
spikes and still produced zero MN11D/V spikes. In a separate broad stimulus probe,
stimulating pharyngeal sensory groups along with labellar sweet receptors elicited two
MN11D/V spikes. The broad probe includes mixed sensory subtypes and cannot establish
normal ingestion. The body model currently supplies tarsal and labellar input to this
loop. It does not simulate liquid passing through the pharynx or the resulting sensory
feedback. [Density calibration](https://github.com/gianlucamazza/flymsg/blob/main/docs/model.md#synapse-weight-scaled-for-synapse-density)
· [Pharyngeal sensory control of swallowing](https://pmc.ncbi.nlm.nih.gov/articles/PMC11616994/)

A fixed-drive body calibration established a separate geometric limit. With no walking and
the existing fully extended mouth, the lowest tip point was 0.173 mm above the floor. With the
articulated neck at 12° down, the lowest point was 0.063 mm. At 15° down, the tip spent 0.78 s
continuously within the 0.06 mm contact height. These are actuator-envelope measurements with
forced commands and no feeding score. `neural_neck_pitch = true` enables an experimental neck
decoder in the native loop. It reads only the bilateral CvN7 spikes (CB0831 in FlyWire) and
drives the neck toward a 15° downward pose at saturation. This uses the upper end of the
reported 10–15° convergence range. The rate conversion is a model assumption. The native
trace carries both the neural request and the pitch target received by the body.
[CvN7 activation and head posture](https://doi.org/10.1038/s41586-024-07222-5)

In a separate MaleCNS assay, labellar sucrose generated 39 CvN7 spikes. A left or right
foreleg sucrose input to LgLG4 alone reached the ascending taste relay but generated zero
CvN7 spikes. That leaves a gap between the first taste on the leg and reaching with the
mouth. Including both LgLG4 and LgAG2 at 50 Hz increased left foreleg AN01B004 output from
19 to 29 spikes and produced two CvN7 spikes. Foreleg stimulation still produced zero
spikes in Bract I/II, Roundup, the extension group or the pharyngeal pump. The downloaded
graph contains 378 and 245 synapses from AN01B004 to Bract I and II, 319 from Bract II to
Roundup and 381 from Roundup to MN9 across the corresponding types. The wiring is present
and the model failed to recruit the pathway with the tested sensory inputs. Driving both
foreleg receptor groups together and raising the per-cell rate from 50 to 80 Hz increased
relay activity up to 52 spikes, with Bract I/II, Roundup, extension and pump still silent.
The ordinary
12-second MaleCNS development trial also had zero contacts and zero meals.
[Taste circuit and receptor mapping](https://doi.org/10.1016/j.cell.2026.08.016)
· [Gr61a cell responses to sugars](https://doi.org/10.1371/journal.pone.0056304)

The latest FlyWire and MaleCNS integration checks each completed 30 coupling samples
with neural neck commands and passed the independent actuator and pump audit. The MaleCNS
check began with sugar within tarsal reach to check the contact path and recorded zero meals.
The native controller has yet to produce a verified meal in these development trials. The
frozen 30-second confirmation and its three replay selections remain pending.

#### Sensory-rate and physical-contact tests

The same 0.60 s labellar sucrose pulse produced 85 FlyWire MN11D/V pump spikes and
two MaleCNS spikes at 100 Hz per modeled receptor. Both models produced zero pump
spikes at 50 Hz. Both clean and bitter controls returned zero. At an 80 Hz labellar
pulse, FlyWire seed 24303 produced 163 pump spikes and a 0.72 s uninterrupted pump
readout. It was a receptor-only assay with no body. Both earlier FlyWire seeds
produced sustained readout at 85 Hz (0.64 s and 0.50 s).

The optional `sucrose_sensillum_rates` profile uses about 80 Hz for labellar L8 and
120 Hz for front-tarsal f5s at 100 mM sucrose, read from Figure 3 supplement 1. The
experiment applies those representative high-response sensillum rates to the
mapped sweet cells, as an upper-strength test. They are individual recordings.
The profile remains off by default.
[Wang et al., sucrose responses by sensillum](https://doi.org/10.7554/eLife.81703)

| MaleCNS receptor stimulus, seed 24325 | Extension spikes | CvN7 spikes | MN11D/V pump spikes |
| --- | ---: | ---: | ---: |
| One foreleg, 50 Hz | 0 | 0 | 0 |
| One foreleg, 120 Hz | 0 | 0 | 0 |
| Two forelegs, 120 Hz each | 0 | 16 | 0 |
| Labellum, 80 Hz | 28 | 52 | 0 |
| Two forelegs, 120 Hz each, and labellum, 80 Hz | 29 | 57 | 4 |

The last arm sustained the pump readout for 0.14 s. In a separate assay, candidate
yeast-odor input through VC3 recruited MN9 in MaleCNS. Adding 50 Hz tarsal sugar
and the tested foreleg mechanosensory inputs did not recruit the pump. A yeast
odor, sugar and mechanical stimulus combination has been observed to strengthen
feeding initiation in live flies.
[Multisensory feeding study](https://pmc.ncbi.nlm.nih.gov/articles/PMC7896327/)

Two matched 2.00 s MaleCNS body runs began deliberately within foot reach
(seed 24331). Both forefeet touched sugar in all 100 samples in each arm. The
minimum labellum height was 0.328 mm with the default rates and 0.415 mm with
the published-rate profile. The contact limit was 0.06 mm. Both arms had zero
labellar contacts, zero pump spikes in the scoring windows and zero meals.
These runs isolate the reach failure and provide no search measurement.

#### Wind and visual relay tests

In the calibrated FlyWire model, left, right, front and rear wind all recruited
Johnston's organ C/E cells. AMMC A1, the LHPV6q1 wind-projection candidate,
WL-L/LAL138, ER1, LNOa, PFNa and EPG fired zero spikes in every arm. The candidate
projection neuron's peak measured voltage was −50.37 mV and WL-L's was −51.89 mV,
below the model's −45 mV threshold. Recorded WL-L cells in live flies fire at
31 ± 12.6 Hz at rest and modulate that activity with airflow. The current model
is silent at rest for this relay and cannot express that observed modulation.
[Wind-to-compass physiology](https://pmc.ncbi.nlm.nih.gov/articles/PMC7507644/)

With the same wind inputs and seed, the unmodified FlyWire model produced one
WL-L spike in one lateral condition. The projection candidate and all recorded
downstream relays and compass cells still produced zero. The navigation failure
thus occurs with the unmodified model as well as with the calibration.

A moving dark stripe passed through the current lamina encoder. Neither eye's
stripe recruited MeTu, TuBu, ER1/2/4d, EPG, PFNa or PFL3 in this assay, including
when paired with wind and odor. This result applies to the tested encoder and
stimulus. The trial protocol, settings and traces for these diagnostics are under
`runs/brain-feeding/native-continuation/`.
[Visual input pathways to the compass](https://pmc.ncbi.nlm.nih.gov/articles/PMC11446847/)

#### Isolating false mouth commands and recovering extension

The earlier embodied contact traces recorded eight and six MN9 rostrum spikes,
respectively, and zero MN4a haustellum or MN6 labellar spikes. The current body
adapter pools those motor neurons into one command for both mouth joints. In a
fixed-input replay, driving each joint only with its associated motor group
increased minimum mouth height from 0.328 to 0.522 mm in the default-rate arm and
from 0.415 to 0.548 mm in the high-rate arm. The pooled command moves the haustellum
even when its own motor group is silent. The replay used a simplified uncoupled
model. Live flies show both joint-specific activation and mechanical coupling.
[Mouth anatomy and joint-specific motor experiments](https://doi.org/10.7554/eLife.54978)

At MaleCNS seed 24401, clean air with the existing receptor resting rates produced
33 pooled MN9 spikes in 0.5 s. Adding taste on both forefeet produced 38 and no
MN4a activity. Applying the cell-type factors reported by an independent simulation
to presynaptic output produced 42 MN9 and 8 MN4a spikes in the clean-air control,
and 108 MN9 and 139 MN4a spikes with tarsal taste. With odor, the same comparison
was 49 to 85 MN9 spikes and 17 to 95 MN4a spikes. With labellar sucrose, this
diagnostic produced 125 MN11D/V spikes. The factors are model parameters and
were selected outside the arena using simulated physiology. The tested result
is the difference above a matched odor baseline.
[Source of the cell-type factors](https://github.com/Lulzx/fly-brain/blob/main/docs/20-roadmap.md#m3-the-proboscis-motor-neuron-that-cannot-be-quieted--done-and-the-error-was-in-two-places)

In the repeat of the 2 s, within-reach seed 24331, these presynaptic factors
lowered the minimum mouth height from 0.415 mm to 0.144 mm. It recorded 41 MN9
and 38 MN4a spikes, and both forefeet stayed on the food for all 100 samples.
The mouth stayed above the 0.06 mm contact limit. Zero bouts were scored.

The MaleCNS loader now applies the existing `antennal_lobe` and `al_gap_total`
options on its own signed graph. The restriction on chemical relay-to-relay
connections preserves multiglomerular types written with either the `M_` prefix
or an explicit `+` in the glomerulus name. In the exploratory circuit assay
at seed 24402, the antennal-lobe chemical exclusions silenced the unintended
GNG494–GNG120–MN9 clean-air activity and kept the left-odor DNa02 response.
The right-sided DNa02 population remained silent in that assay. The diagnostic
simulates the known antennal-lobe physiology without changing sensory stimuli
or sending commands to the motor neurons.

With the two calibrations combined, the matched clean-air assay remained quiet
in MN9. Both-forefoot sucrose still failed to recruit MN4a. Labellar sucrose
recruited 177 pump spikes with chemical exclusions and 242 with additional
electrical coupling. In both 2 s body diagnostics (seed 24331), the neck command
reached 15° but mouth extension stayed below 0.075. Minimum mouth height was
0.473 and 0.474 mm. Neither arm touched the mouth to food or recorded a meal.
The combined setup therefore separates the two unresolved stages. Forefoot
input still fails to recruit reliable reach. The simulated pump can respond
when the mapped labellar receptors receive sugar.

The next sensitivity test used the identified ascending taste relay AN01B004.
Scaling its outgoing synapses fourfold in the measured-lobe model left the
clean-air motor groups silent. Left forefoot sucrose recruited 48 MN9 spikes
and 67 MN4a spikes. Right forefoot sucrose recruited five MN9 spikes and zero
MN4a spikes. Bilateral taste recruited 80 and 106, respectively. These are
model responses to a 0.5 s pulse in development seed 24402.

The MaleCNS dataset has 348 synapses from right Roundup to left MN9 and 25
in the mirrored route. FlyWire has 472 and 424 for the homologous routes.
This is an anatomical difference between the two reconstructions with a
plausible effect on handedness. It does not establish which precise edges,
if any, account for the simulated response difference.
[Mapping of the ascending leg-taste circuit](https://doi.org/10.1016/j.cell.2026.08.016)

At the same within-reach position as the earlier body diagnostic, the relay
gain with measured antennal-lobe exclusions reached a minimum mouth height
of 0.223 mm. Adding electrical coupling reached 0.158 mm. Both arms finished
2.00 s with zero verified meals. The gain remains a sensitivity experiment
because the right-foot response was incomplete and the body result failed.

Deterministic replay reproduced the sampled labellum heights and recorded the
actual joint angles. At the 0.158 mm minimum the physical neck was pitched
18.2° down, with rostrum and haustellum at −50.6° and 60.5°. The nearest
pose thus already had substantial neck pitch. It fell short during partial
mouth extension, without the sustained full extension of the earlier physical
envelope check.

#### Repeated forefoot response and loss of sustained extension

The fourfold ascending relay sensitivity test was repeated with identical
stimuli on two fresh development seeds. Each pulse lasted 0.5 s. Clean air
produced zero MN9 and MN4a spikes in all three seeds.

| Seed | Left forefoot MN9 / MN4a | Right forefoot MN9 / MN4a | Both forefeet MN9 / MN4a |
| --- | ---: | ---: | ---: |
| 24402 | 48 / 67 | 5 / 0 | 80 / 106 |
| 24403 | 85 / 124 | 8 / 0 | 76 / 114 |
| 24404 | 88 / 125 | 94 / 148 | 65 / 91 |

The right-foot failure is intermittent. Its circuit can recruit both motor
groups under this calibration. The two new physical trials with chemical and
electrical calibration both ended with zero verified meals. The minimum
labellar landmark heights were 0.481 mm (24403) and 0.079 mm (24404). Both
forefeet stayed on the patch in all 100 samples per trial. In 24404 the static
mesh's distal surface reached 0.043 mm above the floor. Projecting straight
hair tips along the local outward normals at the high end of the measured
length range (50 µm) left at least 0.0012 mm clearance in this replay. That
envelope is an approximation, not a contact event. The registered landmark
and 0.06 mm limit stayed in use.
[Measured taste sensillum lengths](https://elifesciences.org/articles/64317)

The isolated 1.4 s taste pulse (seed 24405) showed that simulated receptor
activity persisted while the mouth command diminished. Counts in the early
and late 0.40 s windows were 1,021 and 1,034 for the two tarsal receptor
groups together, 58 and 7 for MN9, 81 and 5 for MN4a, and 157 and zero for
MN11D/V. Silencing Sink/DNg61 reproduced the intact totals. Silencing
Roundup/GNG108 increased the late MN9, MN4a and MN11D/V counts to 79, 116
and 174, respectively, with a concurrent reduction in MN6. Cutting the
feedback from DNg103 only to the taste receptors also restored some late
activity. These perturbations locate competing pathways in the model.
They change the network and do not establish physiological repair.

The separate-joint replay used the approximate 23° and 17° movements at the
haustellum under isolated MN9 and MN4 activation as anchor points. Its
simultaneous response was interpolated up to the existing travel limit.
That version moved the mouth farther from the surface in all three replays.
The controlled study also reports separate joint onsets, with mean
haustellum onset about 75 ms after rostrum lifting.
[Isolated joint activation](https://doi.org/10.7554/eLife.54978) ·
[Timing of the natural extension sequence](https://doi.org/10.7554/eLife.19892)

In the odor assay, four simulated hours of food deprivation amplified the
projection-neuron response. It still produced zero rightward spike difference
in DNa02 under the strong right-antenna input, with one spike on each side.
The baseline right-side pulses excited the antennal relay even when both
steering groups stayed silent. The raw bilateral male ORN-to-PN synapse
totals already favor same-side projection neurons (about 1.76:1 across
the sampled cells), so a global extra ipsilateral multiplier would duplicate
some of the asymmetry.
[Measured asymmetry at antennal output](https://pmc.ncbi.nlm.nih.gov/articles/PMC3590906/)

In seed 24405, removing either of two candidate Roundup output routes
(GNG473, or DNge031 and DNge051 together) reproduced the intact early and
late mouth motor counts in the 1.4 s receptor pulse. Neither cut reproduced
the effect of silencing all Roundup cells in that assay.

The paired body trial compared an intact brain with Roundup silenced using
the same development seed and ascending relay gain. In both 2 s runs both
forefeet stayed on sugar for all 100 samples. Minimum labellar heights were
0.308 and 0.309 mm, respectively. Both runs had zero pump spikes, zero
mouth contacts and zero meals. The effect seen with direct receptor
stimulation did not carry over to the same seed in the embodied loop.

A separate headless replay held the recorded tarsal contact sequence fixed
and added the recorded antenna intensities, with wind absent in all arms.
Over the late 0.40 s, the intact brain produced 177 extension motor spikes
without odor and 254 with odor. Pump counts were six and two, respectively.
Silencing Roundup during the replay increased late pump counts to 153 and
160. Both physical trials had eight extension spikes in the first 0.40 s
and none in the late window, with no pump spikes. Odor alone did not
reproduce the loss of extension in the embodied trial.

In a second replay of the first 0.40 s, both arms received the same recorded
tarsal contacts and odor. Adding the recorded wind rates reduced extension
spikes from 215 to eight and pump spikes from seven to zero. The 20 ms
extension totals matched the intact physical trial in all 20 bins. Wind
rates were replayed at the trace's 0.01 Hz precision. This identifies a
wind-dependent suppression in this seed and model. Whether the responsible
pathway reflects fly physiology or the wind encoder remains open.

#### Replication in the embodied loop

Both forefeet remained on sugar in all 100 samples of each matched 2 s
development run. The control removed receptor drive from Johnston's
organ while retaining the same wind field, odor and brain. Pump totals
include every MN11D/V spike in the trial.

| Seed | Wind receptors | Minimum landmark height (mm) | Longest mouth contact (s) | Pump spikes | Verified meals |
| --- | --- | ---: | ---: | ---: | ---: |
| 24407 | Active | 0.495 | 0.00 | 0 | 0 |
| 24407 | Disconnected | 0.056 | 0.06 | 32 | 0 |
| 24408 | Active | 0.486 | 0.00 | 0 | 0 |
| 24408 | Disconnected | 0.059 | 0.02 | 39 | 0 |

The deterministic body replay reproduced the logged heights within
0.00051 mm at all 200 samples of the disconnected trials. At the 24407
minimum, the neck pitched down 18.23°. The angle fell to 15.05° at the
first missed sample after contact while the two mouth joint angles
changed by less than 0.12°. In 24408 the neck pitched down 14.51° at
contact and 13.76° at the next sample, again with nearly constant mouth
joint angles. Head and body pose require attention even when the
proboscis is almost fully extended.

The annotated model drives 157 left and 110 right zone-E cells and 46 left
and 22 right zone-C cells. The public dataset also lists seven left and 95
right Johnston's organ cells with an unresolved zone. The driven-count
asymmetry alone cannot distinguish anatomy from incomplete typing.
No mapped C/E neuron connects directly to the measured taste groups or
mouth motor neurons. Three-edge candidates include pIP1 through DNge031,
GNG582 and DNg90 toward extension circuits, and GNG494 through GNG063
and MNx01 toward the pump. In the 24405 wind replay, cutting the named
pIP1 outputs raised extension counts from eight to 17 in the first
0.40 s. Cutting the named GNG494 outputs reproduced the intact counts.
Both cuts left the pump silent.
[MaleCNS pIP1 connectivity](https://reiserlab.github.io/celltype-explorer-drosophila-male-cns/types/pIP1_L.html)

Yorozu et al. Figure 5b puts zone-E population calcium at about 0.28 at
0.01 m/s, 0.47 at 0.05 m/s and 0.52 at 0.5 m/s. The model plume uses
0.04 m/s downwind before crosswind meander. The figure supports a
substantial response at this speed and gives no absolute rate per cell.
In a fresh-seed onset replay, applying an illustrative 0.82 multiplier
for the interpolated relative response gave 71 extension spikes versus
35 at the current wind setting. Both had zero pump spikes. This test
does not calibrate the conversion from calcium to spikes.
[Wind-receptor measurements](https://pmc.ncbi.nlm.nih.gov/articles/PMC2755041/)

The opt-in `native_measured_wind_axis` uses the approximately 22° normal
to the resting arista measured by Suver et al. instead of the original
45° model angle. It keeps the existing cosine projection, airflow and
full-scale receptor rate. The replay rebuilt the original zone rates in
all 150 samples of both 24412 vision traces. At the first sample, the
22° axis reduced right zone E from 31.59 to 6.62 Hz and left zone C from
57.49 to 40.58 Hz. In 22 temporal and 19 instantaneous samples, the
active right-side group switched from E to C. The other side’s active
group remained the same in these traces.

In the pinned MaleCNS graph, the right pIP1 relay receives 521 contacts
from right zone E and has 65 cholinergic contacts onto the right GNG127
walking inhibitor. Over the same archived temporal trace, the measured
axis reduced the mean presynaptic rate weighted by the 521 contacts from
19,888 to 8,225 contact-Hz. That calculation predicts reduced input to
pIP1 without predicting its spikes or the fly’s behavior. The two
embodied development arms use identical seed, wind field, initial pose
and matched random draws for the other sensory inputs. Neither arm uses
a held-out layout. [Antennal displacement measurements](https://doi.org/10.1016/j.neuron.2019.03.012)

A 6,222-cell reduced graph replayed the first 0.60 s of the same archived
odor and wind, with individual external draws matched between arms and
without visual inputs. Across three seeds, the 22° encoder yielded 12–14
pIP1 and zero GNG127 spikes. The original encoder yielded 36–41 pIP1 and
0–2 GNG127 spikes. With wind input removed both groups were silent.
DNg97 and DNg100 were silent in all nine reduced-graph runs. The test
confirms lower relay recruitment in that graph and leaves the effect on
walking to the embodied comparison.

Both embodied arms completed 50 windows with matching source fingerprints,
initial conditions, and settings apart from the selected angle. The 22°
arm had 31 GNG127 spikes and zero DNg97/DNg100 spikes. The 45° arm had
50 GNG127 spikes, one DNg97 spike, and zero DNg100 spikes. Neither reached
food. Net movement was 0.012 mm and 0.019 mm, respectively. The 22° arm
omitted both pIP1 cell IDs from its observer, so the corresponding whole-CNS
spike count is unavailable. The 45° arm recorded 14 pIP1 spikes. This
comparison shows reduced GNG127 activity and no recovery of walking.

#### Cervical motor recordings and physical calibration

Both 24407 physical trials were repeated with every MaleCNS cell
annotated as exiting the cervical nerve added to the readouts. After
removing the added readout columns, all 100 rows in each repeat matched
the corresponding original trace. There was no intervention on the
brain or body apart from the existing matched wind-receptor control.

| Cervical motor group | Spikes with wind receptors active | Spikes with wind receptors disconnected |
| --- | ---: | ---: |
| CvN4 | 110 | 2 |
| CvN5 | 318 | 28 |
| CvN6 | 97 | 66 |
| CvN7 | 145 | 45 |
| GNG641 | 473 | 396 |
| GNG648 | 419 | 290 |

BANC Supplementary Data 5 identifies CvN4–7 as neck-pitch motors and
GNG648 as a neck-roll motor. GNG641 lacks a directional annotation in
that table. One reviewed BANC match links its MaleCNS left cell to
CvN9, outside the CvN1–8 action fields in Gorko et al. Figure 4.
Gorko et al. map CvN4 to VL2 and CvN5–7 to the same VL1 muscle. The
omitted motor outputs merit physiological calibration. Treating them
as independent copies of CvN7 would misrepresent their shared actuator.
All four identified pitch groups fired more with wind present, while
mouth extension and pump groups stayed silent in that run.
[BANC annotations and reviewed matches](https://doi.org/10.7910/DVN/7WTH1N) ·
[Neck motor actions and muscle assignments](https://doi.org/10.1038/s41586-024-07222-5)

The authors' Figure 2 validation trajectories also give an independent
check on the current CvN7 decoder. For 230 stimulated and 309 control
trials starting near neutral, the difference of the median pitch
changes was 6.43° at 0.10 s and 9.17° at 0.30 s. The corresponding
isolated simulator values were 14.47° and 14.54° for a 0.30 s pulse of
one spike per side per 20 ms, which saturates the current readout.
The simulator had no food. The experimental cohort used optogenetic
stimulation in tethered flies. The published trajectories provide an
independent kinematic calibration target. A per-spike gain requires a
shared spike-rate calibration between the two experiments.
[CvN7 validation dataset](https://bitbucket.org/stephenhuston/code_data_gorko_et_al/src/master/figure_2/2fg/)

The validation file marks the light-on interval from 0 to 304 ms. Its
near-neutral stimulus/control pitch difference was still 10.22° at
600 ms. A kinematic fit put the release time against its two-second
search bound. The current simulated response was 5.80° RMS from the
held-out median curve from 0 to 600 ms. The validation file contains
head trajectories and light timing. Estimating muscle release would
also require the corresponding CvN7 spike train after light offset.

#### Wind-related over-hyperpolarization

The 24405 replay held recorded forefoot contact and odor constant and
sampled membrane voltage every 4 ms. Adding recorded wind changed
tarsal spike counts from 1,342 to 1,303, the ascending relay AN01B004
from 64 to 49, Roundup from 74 to one, and GNG120 from 28 to one in
the first 0.50 s. Total extension spikes fell from 258 to eight and
pump spikes from nine to zero. The original signed-current model
drove MN9 to −140.8 mV with taste, odor and wind, and to −144.9 mV in
a separate wind-only stimulus. MN11D reached −98.5 mV in the combined
condition. These are voltages inside the simulation.

GNG130, GNG180 and GNG281 contributed the largest negative weighted
presynaptic spike totals in the wind-only MN9 assay. The totals rank
candidate inputs and omit the loss of events during refractory time.
The static graph has no direct C/E wind-sensory projections to those
groups. Among the two-edge excitatory paths from zone E, candidate
relays include GNG557 to GNG130 and SAD093 to GNG281.

An isolated conductance variant applied 0 mV and −70 mV fast
excitatory and inhibitory reversal potentials. Each edge delivers
the same nominal current as the original at the model's −52 mV resting
potential. Synapse signs, counts, timing and sensory stimuli were held
fixed. A strong inhibitory stimulus in a two-cell unit test reached
−69.20 mV with conductance and −959.44 mV with the original current.
Restoring the conductance model's saved state reproduced the unit
test voltage exactly. With the full brain and wind alone, the recorded
MN9 minimum changed from −144.9 mV to −66.8 mV.
[A conductance-based Drosophila network model](https://doi.org/10.1038/s41467-017-00191-6)

The full conductance variant also weakened a known positive neural
control. Recorded forefoot taste and odor with wind absent produced
one extension spike and no pump spikes in the 0.50 s window
(258 and nine under the original dynamics). Nearby excitatory
and inhibitory voltages alter the conductance driving force even
when edge strengths agree at rest. The rest match alone was
insufficient to preserve the feeding pathway.

Under recorded taste, odor and wind the full variant kept MN9 above
−66.8 mV and produced one extension spike and zero pump spikes in that
window. In the matched two-second physical diagnostic it produced
17 extension spikes versus eight with the original model. The minimum
mouth landmark height changed from 0.308 to 0.271 mm. Both forefeet
remained on the patch in every sample. Both trials scored zero mouth
contacts, pump spikes and meals. The current controller remains the
reference for development and the registered confirmation is pending.

An inhibition-only variant retains the original excitatory currents
and applies the −70 mV reversal only to inhibitory synapses. Its
excitatory-only unit test reproduced the original spike counts and
voltages exactly. With the same combined taste, odor and wind
replay it produced 17 extension spikes and zero pump spikes, with an
MN9 minimum of −67.3 mV. This verifies a partial motor response with
the original excitation. In the matched two-second physical trial,
both forefeet remained on sugar at every sample. The variant generated
59 extension spikes. The two pump spikes fell in a single 20 ms input
window at 1.62 s when the mouth landmark was 0.418 mm high. The minimum
height was 0.103 mm. The trial produced zero mouth contacts and meals.

A full-conductance replay normalized the same edges at the model's
−45 mV spike threshold. Taste and odor without wind recruited 110
extension and two pump spikes in 0.50 s, compared with one and zero
for the rest-matched conductance replay and 258 and nine for the
original current replay. With wind present, threshold matching gave
24 extension spikes, zero pump spikes and an MN9 minimum of −66.6 mV.
Matching near threshold restored part of the positive control and
still left the pump silent with all sensory inputs.

The matched 24405 physical sensitivity test used 0.82 of the original
wind-receptor drive with the arena airflow and odor field held fixed.
Both front feet stayed on the patch for all 100 samples. Extension
increased from eight to 96 spikes over two seconds. The minimum mouth
landmark height fell from 0.308 to 0.104 mm. The trial finished with
zero mouth contacts, pump spikes and meals. This receptor-dose test
and the other within-reach diagnostics are excluded from confirmation.

#### Mouth contact with live pump activity

The fourth arm combined the inhibitory reversal with the 0.82 wind
receptor dose in the same two-second 24405 layout. The normal arena
airflow and odor field were present. The commanded drives came from
the same annotated motor groups, and the official verifier applied
the existing 0.06 mm height and 0.40 s duration criteria.

| Synaptic model | Wind receptor dose | Extension spikes | Pump spikes | Lowest tip (mm) | Mouth contact samples | Verified bouts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 1.00 | 8 | 0 | 0.308 | 0 | 0 |
| Original | 0.82 | 96 | 0 | 0.104 | 0 | 0 |
| Inhibition-only reversal | 1.00 | 59 | 2 | 0.103 | 0 | 0 |
| Inhibition-only reversal | 0.82 | 268 | 253 | 0.014 | 7 | 0 |

The combined arm had one contact sample at 1.76 s and six consecutive
contact samples from 1.80 through 1.90 s. The live pump readout was
active in all seven. Fresh pump spikes occurred at 1.76 s, and the
rolling readout carried the earlier activity into the six-sample
contact. The longer contact covered 0.12 s of sampled time, and both
servings stayed full. This is a within-reach response with wind
receptor input, odor and sugar. Search, a sustained bout, and sequential
feeding remain unverified. The experimental parameters have yet to be
qualified on independent layouts.

In the combined arm, fresh pump spikes stopped at 1.80 s. At the
first sustained-contact sample, relative neck pitch was 18.2° down.
It fell to 11.7° at 1.92 s when the tip rose past the contact limit.
Over those samples the mouth motor command stayed above 0.98 of its
range and both mouth joints extended farther. The head rose and
fresh pump spikes ceased. The trace alone does not establish what
caused those changes.

An offline MuJoCo replay kept the original physical torso trajectory
and inspected the same mouth landmark at the existing full-extension
joint angles. At the recorded neck angles, the counterfactual tip fell
within the contact distance and height in 91 samples, with 87
consecutive. The as-recorded mouth had zero qualifying samples. This
test checks the existing joint envelope in the recorded stance. It
does not report an actual contact and does not change the controller.

The same combined variant was tested on a new within-reach layout at
seed 24410 for four seconds. Its longest mouth contact contained 24
samples from 2.92 to 3.38 s (0.48 s of sampled time). The pump readout
was active for the first 20 samples. The feeding state began in the
next sample and held for 19. The scorer requires 20 samples with all
three conditions and verified zero bouts. Both food balances stayed
full. This diagnostic did not test searching for either serving.

Two 24405 controls used the same combined variant, initial pose, and
plume. Removing taste from the patch gave five extension spikes and
zero pump spikes or mouth contacts. Disconnecting only labellar taste
kept tarsal taste and mouth contact sensing. All recorded brain spike
counts matched the sugar arm until the first mouth contact, at 1.76 s.
With labellar taste disconnected, fresh pump spikes continued through
1.82 s instead of ending at 1.78 s. The ensuing mouth-contact interval
lasted at least 10 samples through the two-second cutoff, versus six
samples with the original labellar input. Both scored zero bouts. The
matched intervention shows that the modeled labellar input affects
pump and contact timing in this layout. It does not show that losing
labellar sensation is a viable feeding controller.

The current encoder applies the representative L8 rate of 80 Hz to
every mapped labellar sugar receptor on contact. Digitizing the
D. melanogaster bar means at 100 mM sucrose in Wang et al. Figure 3C–E
gave about 50 Hz across 11 small sensilla, 86 Hz across nine large
sensilla, and 37 Hz across 11 intermediate sensilla. The unweighted
mean across those 31 sensillum means was approximately 56 Hz. A
matched 24410 trial tested that uniform mean over four seconds. It
produced 74 pump spikes and an 11-sample feeding-state interval,
versus 100 spikes and 19 samples at 80 Hz. The 56 Hz trial scored
zero bouts. Assigning rates to specific MaleCNS receptor neurons
requires a validated sensillum map.
[Labellar sucrose recordings](https://elifesciences.org/articles/81703#fig3)

#### Filling and swallowing are separate motor outputs

The 24405 contact diagnostic was repeated with 133 additional
pharyngeal readouts. All 100 recorded rows agreed on their shared
channels. MN10 fired 107 times and the MN11D/V pump group fired 253
times. MN12D produced zero spikes, including at mouth contact. The
published fly experiments assign MN12 to cibarial filling and MN11
to emptying. The observed burst therefore supplies no evidence of
the filling phase. The model still has no liquid-transport feedback.
[Cibarial swallowing experiments](https://pmc.ncbi.nlm.nih.gov/articles/PMC11616994/)

The mapped MaleCNS accessory-pharyngeal mechanosensory groups were
silent in that recording. Four ENS2 cells provided most of the direct
sensory synapses to the tested pump motors in the static graph, with
704 annotated cholinergic synapses to MN11D and 284 to MN12D. Other
candidate inputs include aPhM5, with 27 to MN12D, and aPhM2a, with
34 to MN11V. An independent crosswalk of the published FlyWire aPhN2
list found three reviewed links to MaleCNS through BANC, spanning
ENS2, aPhM1 and aPhM2b. It does not identify a complete set of cells
for a specific mechanical stimulus.
[Pharyngeal sensory connectomics](https://pmc.ncbi.nlm.nih.gov/articles/PMC13545389/)

A membrane-state diagnostic reproduced all 100 trace rows of the
instrumented control without changing the controller. MN12D emitted
zero spikes, including all seven physically contacted samples. Its
highest sampled end-window voltage was −52.11 mV, and −52.90 mV in
the contacted windows. The emptying groups emitted 253 spikes overall.
The largest negative weight-by-spike totals at contact came from
GNG099, GNG116 and MNx01. GNG116 has 375 annotated GABAergic synapses
onto MN12D, versus 32 onto MN11D and 2 onto MN11V. The totals rank
candidate sources and omit delays and integration. A matched
near-contact ablation removed 29 connection rows from those sources
onto MN12D. It restored 35 filling motor spikes, of which one occurred
during mouth contact. Every window with a filling spike also contained
emptying spikes. The fly's motion, neural motor commands, contacts,
and remaining food matched the baseline at every sample. Both arms
scored zero meals. The ablation is excluded from the benchmark.

A reduced cibarial chamber replays the recorded MN12 expansion and
MN11 compression with liquid intake possible only during physical
mouth contact. The model uses approximate 91 ms filling and 54 ms
emptying strokes from the wild-type data. It conserves liquid and
uses chamber volumes as its unit. Saturating active bins for the
diagnostic gave zero transferred volume for the intact arm. The
ablation gave zero with concurrent effort and 0.110 chamber volumes
when either motor phase was assigned the first half of a shared
20 ms bin. These estimates depend on the assumed within-bin effort
and order. The replay is observational and leaves meal scoring alone.
[Measured pump phases](https://elifesciences.org/reviewed-preprints/88614v2/figures)

With exact spike timestamps, the replay also reports firing order
only in windows bounded by two successive mouth-contact samples.
It drops unfinished pairs whenever contact breaks. The earlier
ablation had one filling spike in a bin tagged with contact at
one boundary, but zero filling or emptying spikes in bins with
contact at both boundaries. This check measures the order of
recorded motor spikes independently of the chamber assumptions.

For live logs, the timing check now uses each window's recorded start
and end geometry. Legacy logs use the next sample's contact reading to
bound the current window. A change of serving clears unfinished pairs
even when both samples show wet contact. The earlier ablation still
has zero filling or emptying spikes in two-edge wet windows after the
alignment correction.

Paired electrophysiology places MN12V at the start of the normal
cycle, followed by MN12D, MN11V and MN11D. Supplementary Fig. 5b
identifies MaleCNS cell 10047 as MN12V. The v1.0 atlas labels it
MNx02 and cross-references FlyWire type CB0904. The authors' analysis
uses one CB0904 cell per side in FlyWire. In MaleCNS, 26137 is the
only other cell with that type and the opposite PhN exit side. Its
assignment is inferred from that pairing. Both have an unclear
transmitter prediction, so the baseline excluded their central
outputs. The pinned graph has 313 outgoing synapses from 10047 and
722 from 26137. The original contact log omitted both cells.
[Published motor identification](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41593-026-02412-y/MediaObjects/41593_2026_2412_MOESM1_ESM.pdf)
[Authors' FlyWire analysis](https://github.com/Junjie-Yi/Motoneurons-generate-motor-sequences-via-a-feedforward-disinhibition-cascade/blob/c2f846ffcaf32f5f4ad215262ac877fbb69b5fc0/connectome%20analysis/disinhibition_circuits.py)

The same physiology study identifies glutamatergic pump outputs
and demonstrates a central disinhibitory pathway. The current
MaleCNS release predicts acetylcholine for all five mapped MN11D
and MN11V cells and labels the four MN12D cells unclear. In the
signed baseline that makes the 249 MN11V-to-GNG099 contacts
excitatory and excludes MN12D output. The development trial on
24405 changes the three mapped pump groups to glutamate before
loading the connection rows. It uses the existing negative sign
assumption at central targets and preserves contacts, timing,
sensory input and motor decoding. A synthetic graph verified
restoration of omitted output and the sign change while preserving
an unrelated inhibitory input. In the matched two-second body
trial, the variant made zero mouth-contact samples and emitted two
MN11D spikes and zero MN11V or MN12D spikes. The intact trial made
seven mouth-contact samples and emitted 253 MN11D/V spikes and
zero MN12D spikes. The two earliest MN11D spikes appeared in both
trials. The corrected trial's exact timestamps were 64.8 and
65.5 ms. The neck command diverged at 0.18 s, before the first
mouth contact in the intact trial. The lowest mouth height was
0.148 mm with the variant and 0.014 mm in the intact trial. Both
scored zero meals and zero swallowed volume in the reduced replay.
Applying the model's negative glutamate sign across these motor
outputs did not restore reach or pumping under these conditions.
Neither early MN11D cell directly targets the measured extension
or neck motor groups. The two signed two-hop paths with at least
five contacts on each leg both run through inhibitory GNG001 to
MN9. No single direct anatomical path explains the early change
in neck output.
[Motor transmitter and receptor measurements](https://doi.org/10.1038/s41593-026-02412-y)

An isolated 354-cell slice tested the measured rest-to-threshold
differences for MN12D, MN11V and MN11D, under either the release
transmitter assignments or the measured glutamatergic assignments.
Both labellar stimulation and combined foreleg and labellar
stimulation recruited MN9 in every trial. Neither produced filling
or emptying spikes under any tested threshold setting. Direct ENS2
stimulation produced at most three filling spikes in a one-second
pulse, against hundreds of emptying spikes. These are isolated
diagnostics, with three seeds per setting and no embodied feeding.
The slice omitted the newly identified leading cell. A matched
near-contact comparison is queued to record it under native input
and test its published transmitter assignment.
[Extended Data Fig. 5](https://doi.org/10.1038/s41593-026-02412-y)

The two-second 24405 control with the extra leading-motor readout
completed and reproduced the archived pose, commands, mouth geometry
and serving state at all 100 samples. Both leading cells and MN12D
stayed silent throughout the run. The seven mouth-contact samples
contained seven MN11D and two MN11V spikes. The longest uninterrupted
sequence was six samples, spanning 0.10 s between its first and last
samples. No meal was verified. The leading cells received zero logged
GNG174 excitation, and their largest negative input totals during
contact came from GNG116 and GNG099. These input totals weight spikes
by synaptic strength and omit membrane integration. The matched arm
restoring the published leading-cell transmitter completed. It agreed
with the control at all 100 samples in position, heading, motor
commands, mouth contact, serving state, recorded spike counts and the
full pump trace, including exact spike offsets. Both fills stayed
silent and both transport replays returned zero swallowed liquid.

An offline transport replay that includes the published MN12V recording
(`scripts/analyze_pharyngeal_transport.py --include-published-leading`)
also produced zero modeled liquid transport from the 100 archived samples.
There were no filling spikes from either recorded fill group. When spike
timing required contact at both ends of the integration window, there were
also no compression spikes in the sustained-contact windows. The replay
is offline and excluded from benchmark scoring.

The pinned signed MaleCNS graph contains 205 annotated cholinergic
ENS1-to-GNG174 contacts and 451 inhibitory GNG099-to-GNG174 contacts.
PhG9 contributes 425 annotated cholinergic contacts to GNG174. This is an
internal pharyngeal group from the dorsal cibarial sense organ that the
atlas places in a putative aversive cluster. Assigning its physiological
input during feeding requires evidence beyond connectivity.
[Gustatory connectome, Figures 3 and 5](https://www.repository.cam.ac.uk/bitstreams/083e8179-a073-4ab3-8f32-68391534ff49/download)

In isolated signed circuits, pulses to the putative internal sweet PhG1
family at an exploratory 30 Hz elicited 1–4 spikes in the published MN12V
cell in 27 of 27 model and seed combinations. MN12D, MN11D and MN11V were
silent. A 56 Hz labellar pulse elicited zero MN12V spikes in those same
combinations. These imposed pulses were used to test circuit sensitivity.
During a developed physical feeding loop, inputs to internal receptors
will need to reflect the state of the internal tissue or liquid.

MaleCNS pilots can enable `native_pharyngeal_transport` to run the
chamber inside the headless loop at 20 ms coupling. The manifest lists
the MN12D and published MN12V fill cells and MN11D/V empty cells. A spike
selects unit muscle effort for its window in this reduced model. Chamber
volume, liquid volume and swallowed liquid are recorded separately from
the registered contact-and-pump endpoint. Intake requires physical
mouth contact at both ends of the body step. The checkpoint preserves
chamber state, including any remaining liquid.
[Swallowing mechanics and motor roles](https://elifesciences.org/articles/88614)

`python scripts/analyze_pharyngeal_transport.py --audit-live RUN_FOLDER`
checks the registered motor and contact evidence, then reconstructs
liquid transport from recorded spikes and unrounded mouth geometry at
both ends of each step. It traces liquid to the serving where it entered
the chamber. A reported bout has separate transport evidence when all
its steps maintain contact and the fly swallows liquid from that serving
during the bout. The carryover regression keeps the old serving's
liquid assigned to that serving after a food change. The audit also
rejects a mouth trace contradicted by its end-of-step geometry.

The live chamber pilot on seed 24405 reproduced the original 100 pose,
command, mouth and motor samples and the full pump recording. The audit
confirmed five 20 ms windows with contact at both ends. No filling
motor fired during those windows. Aspiration and swallowing were zero
for both servings.

#### Labellar bristle input

The reference native body drives labellar chemical receptors from mouth
contact. It leaves the bristle mechanoreceptors undriven. Zhou et al.
found that a coverslip could elicit opening of the labellar lobes after
proboscis extension. In pinned MaleCNS v1.0, 40 `BM_Taste` mechanoreceptors
have 211 annotated cholinergic contacts onto MN7, 41 onto MN12D, five onto
MN8, and four onto MN1. [Zhou et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC6531006/)

An isolated signed 524-cell slice preserved direct and two-hop paths from
bristle, labellar sugar and leg sugar cells to the feeding motors. In the
24405 contact replay, an imposed 20 Hz bristle input during the five wet
windows recruited two MN7 spikes in each of four repeats. An imposed 60 Hz
input produced one MN12D spike during contact in two of four repeats. Both
leading MN12V cells and the MN11D/V emptying groups were silent throughout
these replay conditions. The bare-surface bristle pulse also failed to
recruit MN7 in this slice. The bristle rates were sensitivity probes, and
the wet windows only bounded their timing. Actual deflection, labellar
movement and closed-loop liquid intake remain unverified. These results
carry no confirmation score.

The opt-in `native_labellar_bristles` development input extends the left
and right distal mouth mesh outward along its vertex normals and samples
clearance from the flat substrate. It drives only the corresponding
`BM_Taste` afferents. The 25 µm reach and 60 Hz full response are modeling
choices. The shape of the biological transduction current is used as a
normalized rate proxy. Food position and state play no role in this input.

The mouth mesh has 49 distal vertices on its centerline seam. Earlier
side masks treated their roundoff-sized lateral offsets as left bristles,
leaving 54 vertices in the left mask and five in the right. The current
encoder excludes the seam, leaving five vertices on each outer side.
A real-body regression confirms that rolling the mounted mouth equally
left and right swaps the clearances. Replaying the 150 recorded 24405
poses exactly changed four of 19 wet input windows. The mean left/right
rate went from 54.87/49.68 Hz to 49.71/49.68 Hz. This measures the sensory
correction on the captured trajectory. The corrected live development run
had 16 wet windows versus 19 in the original, two wet MN12D spikes versus
one, and zero wet MN7, MN8, GNG174, and MN12V spikes in both. Neither
completed a bout. The original swallowed its chamber liquid after contact
ended and the corrected run aspirated no liquid. Both used a shared
external random stream, which can diverge after a receptor changes input.

A headless replay reproduced the recorded body poses and both mouth-height
measurements at every coupling window on 24405. The candidate sensor
responded at 1.76, 1.80, 1.82, 1.84 and 1.88 seconds. Replaying these
geometry-derived rates in the signed slice yielded two to five MN7 spikes
per repeat and one MN12D spike in two of four repeats. The leading MN12V
and emptying MN11D/V groups remained silent. The replay also revealed that
the reference body's collision mask lets the distal mouth mesh go 21.2 µm
below the floor even though the tip marker remains above the floor. The
native confirmation settings and scoring are unchanged.

The separate `native_labellar_floor_contact` option enables MuJoCo
collision between the actual haustellum mesh and the flat substrate. The
replay reused the archived motor commands. With the option enabled, the
smallest sampled distal-mesh clearance changed from −21.2 to +0.97 µm.
The solver recorded mouth contact in four windows. Its deepest reported
substep overlap was 0.092 µm. These are open-loop body mechanics results.

In matched two-second whole-CNS runs on 24405, enabling the bristle input
extended continuous two-edge mouth contact from five to ten windows. The
active run held contact from 1.80 s through the cutoff at 2.00 s. The
disabled control lost contact at 1.90 s. Both had the same code fingerprint,
and the input was the sole settings difference. The first neural difference
occurred at 1.76 s and the first motor and body differences at 1.78 s.
Live audit verified 100 samples and zero aspiration, swallowing and meals
in each arm. With the sensor enabled, the bristle cells fired 456 times
during the wet windows. The filling motors and the recorded MN7 and MN8
cells were silent during those windows. Both arms used the reference
collision settings.

The three-second follow-up enabled both the bristles and the mouth-floor
collision. Live audit found 15 consecutive qualifying two-edge mouth
samples, from 1.80 s to 2.10 s, for 0.30 s of continuous contact. The
mouth lifted through the 0.06 mm clearance limit while its distal point
was still 0.685 mm horizontally from the center of the 1.5 mm patch.
The live filling motor output, aspiration and swallowing were zero.

Across those 15 qualifying windows, MN11D fired 127 times and MN11V
40 times. Both recorded MN12V bindings and all four MN12D cells stayed
silent. The highest sampled MN12D voltage was −57.90 mV, against the
−45 mV model threshold. MNx01, GNG099 and GNG001 contributed the three
largest negative weight-by-spike totals to MN12D in the wet windows.
These tallies identify candidate inputs and omit membrane integration.

The three-second matched comparison kept the bristle sensor enabled
and changed only the floor collider. Both runs used the same source
fingerprint. The collider arm exactly reproduced the archived body and
pump traces, including its 15 consecutive wet windows and zero intake.
The mesh collider first changed body position at 1.74 s.
Bristle rates and neural spikes first differed at 1.76 s. The no-collider
control held 19 consecutive wet windows from 1.80 s to 2.18 s. One
MN12D spike occurred at 2.0951 s, 15.1 ms into an expansion-only window.
The 20 ms chamber model credited 0.220 chamber volumes and emptied the
liquid at 2.66 s after the mouth had lifted. The applied effort covers
the full window, so the volume is a model estimate. There was no
fill-to-empty pair during uninterrupted contact and no qualifying meal.

The published MN12V cell received no logged excitation from GNG174 in
either matched arm, before or during wet contact. Its highest sampled
voltage during wet contact was −52.76 mV without the collider and
−60.77 mV with it, both below the model's −52 mV resting potential.
GNG099 supplied the largest logged negative weight-by-spike total
during wet contact in both arms. This measurement identifies candidate
inhibition while leaving its timing relative to excitation unresolved.

The three-second chamber-stretch candidate on development seed 24405
completed 150 samples. Independent live audit found 19 wet windows and
0.220 chamber volumes drawn from the first serving. The first nonzero
stretch signal followed that intake at 2.10 s and peaked at 13.19 Hz for
the assumed 60 Hz full-scale rate. The matched no-feedback arm held the
same 19 wet windows and aspirated the same amount. Both arms had one
wet MN12D spike, zero leading MN12V spikes, and the same MN11 spike
totals during contact. The stretch arm retained the liquid. The control
swallowed its liquid after losing contact. Neither completed a bout or
depleted a serving. The source fingerprints and all 105 windows before
feedback were identical. The shared random stream can change which
sensory draws occur after feedback begins, so the isolated contribution
of stretch in the embodied comparison remains unresolved.

An offline replay applied the recorded fill and empty motor spikes at
their exact timestamps. Each spike started a saturating muscle pulse
with an assumed duration of 10, 20, or 40 ms. Pulses could carry across
sample boundaries and act simultaneously. The stretch and no-feedback
arms each aspirated 0.110, 0.220, and 0.440 chamber volumes at those
three durations. Neither arm swallowed during physical contact. The
stretch arm retained all liquid and the no-feedback arm swallowed it
after losing contact at all three durations. The transport result held
across these timing assumptions. These are sensitivity settings for the
offline chamber and have no calibrated muscle duration or effect on the
live controller.

A separate 150-window capture on development seed 24405 reconstructed
the onset, delay and sign of every synaptic arrival onto the three
recorded fill groups. The offline replay matched all recorded spike
times and the sampled neural state to within 1.14 × 10⁻¹³. One MN12D
spike and zero MN12V spikes occurred in the 19 wet windows, with zero
meals. Neither of the two connected excitatory GNG174 cells supplied an
arrival to the published MN12V during the three seconds. With the
presynaptic activity held fixed, omitting GNG099, MNx01, GNG001 and
GNG116 inhibition together caused 47 wet MN12D spikes and still left
MN12V silent during wet contact. The all-inhibition-omitted diagnostic
produced 50 wet MN12D spikes and five published MN12V spikes. These
offline omissions show sensitivity to distributed inhibition and cannot
establish that removing it would restore an ordered feeding cycle.

As a reference for cycle length, differencing consecutive intensity
peaks in the authors' Figure 1c data gives 303 pumping cycles from 12
flies. The mean of the 12 fly means is 145.0 ms. The three-second
development capture has enough wet samples for roughly two such cycles
in total, but it does not sustain an ordered cycle or meet the benchmark's
continuous-contact requirement. [Sui et al., Figure 1](https://www.nature.com/articles/s41593-026-02412-y)

In the reduced stretch-feedback circuit, holding the background sensory
draws fixed yielded some swallowing in three of four repeats at the
exploratory 60 Hz full-scale setting, versus zero of four without
stretch. No emptying motor fired during wet contact in that arm. The
three positive volumes were delivered after the mouth detached. One
repeat had a leading MN12V spike during wet contact. These data support
testing a role in pump dynamics and provide no verified meal.

An isolated 723-cell feedforward and recurrent circuit tested internal
sweet taste using only liquid already drawn by live MN12 output. Eight
PhG1a/b/c cells were mapped through the accessory pharyngeal nerves. The
rate was proportional to the modeled sweet volume already in the chamber,
with assumed full-scale rates of 30, 60 and 120 Hz. The 60 Hz arm produced
modeled transport in two of four repeats, compared with one of four
without feedback, but no arm produced a leading MN12V spike during wet
contact. Preserving the external sensory inputs and removing internal
sweetness reproduced the reference. Without a wet inlet, all repeat
runs had zero internal receptor drive and zero transported volume. These
results leave the effect on sustained feeding unresolved.
[Pharyngeal sugar physiology](https://www.nature.com/articles/ncomms7667)

The original simulator advances a shared random stream across stimulated
cells. Adding a receptor input therefore also changes the random draws
used by the other senses. A diagnostic repeat keyed draws by seed, cell,
and neural tick so the shared inputs used identical draws. With that
control, the baseline and all sweet-feedback settings had zero swallowing
and zero leading MN12V spikes during wet contact. In one of four repeats
the 60 Hz variant increased aspiration from 0.440 to 0.659 chamber
volumes. The apparent swallowing improvement did not replicate under
matched background input.

A separate 621-cell sensitivity assay compared the project’s known
fast-transmitter assignments with a literal reading of the alternative
published simulation rule, GABA and glutamate inhibitory and other
sources excitatory. The assays crossed both sign rules with signed
current and conductance-limited inhibition. With the same archived oral
inputs, the literal sign rule produced 9–14 MN9 spikes instead of 0–4.
The leading MN12V cell stayed silent in all four model combinations.
The literal rule includes 104 GNG002 contacts onto MN9 that the project
omits because the MaleCNS transmitter is unclear. The female CB3958
cross-reference is predicted serotonergic. Those contacts cannot be
assumed to provide fast excitation. None of these tests changed the
embodied controller.
[Published model methods](https://doi.org/10.1016/j.cell.2026.08.016)
[CB3958 atlas entry](https://reiserlab.org/celltype-explorer-drosophila-female-adult-fly-brain/types/CB3958_M.html)

#### Inner labellar sensory pathway

A real fly opens its labellar lobes following bristle contact, which
exposes inner taste pegs. MN7 drives labellar abduction. The current
body has one rigid distal mesh and no lobe-opening articulation. Neither
of the three-second development settings recorded MN7 or MN8 spikes
during the wet windows. [Labellar touch experiments](https://pmc.ncbi.nlm.nih.gov/articles/PMC6531006/)
[Labellar motor experiments](https://doi.org/10.7554/eLife.54978)

In the exact pump-arrival recording, all 40 `BM_Taste` cells were
monitored. They produced 837 spikes over 19 wet windows. MN7 and MN8 had
17 and 30 spikes overall, including two MN7 and one MN8 spike in the
1.76 s input window before the first wet window at 1.80 s. Both groups
were silent during the wet windows. A labellar actuator would be needed
to turn that precontact motor activity into measured lobe motion in the
simulation.

The opt-in `native_labellar_abduction` adds a physical hinge and servo
to each labellar lobe. Two pinned MN7 cells on each side drive only that
side through a 25 ms activation filter, with full target at 100 pooled
Hz. Outer touch uses the moving lobe surfaces. The inner surface points
and actual hinge angles are recorded with the motor command. The lobe
shapes approximate the existing distal mouth envelope. The shape, travel,
and muscle dynamics are development parameters. A headless body check
demonstrates unilateral opening and relaxation after the spikes cease.
The matched embodied development assay keeps this geometry in both arms
and disconnects only the labellar servo command in its control. [Labellar
abductor experiments](https://pmc.ncbi.nlm.nih.gov/articles/PMC7316511/)

The two three-second arms matched for the four windows before the first
MN7 command at 0.08 s. The left hinge reached 0.248 rad with its motor
output connected and stayed near its resting target with the output
disconnected. Both arms remained above the liquid surface. Neither had
physical mouth contact or swallowed. Their original inner markers were
separated in the closed pose, so those traces measure marker distance.

The fitted lobes place the medial surfaces at the mouth centerline when
closed and constrain each hinge at that pose. The opt-in
`native_labellar_inlet` additionally gates suction by the actual lip
positions and mouth lateral axis. The reduced inlet requires a signed
5 µm opening with its midpoint in the flat liquid film at both edges of
a coupling window. The clearance and the flat film are development
assumptions. The chamber tracks liquid from each serving through mixing
and compression. A feeding interval depletes a serving only after
continuous exterior contact, live motor output, and measured swallowing
from that serving during the interval. A separate audit reconstructs the
mouth opening, liquid transport and source attribution from the trace.

In a three-second fitted-inlet development trial on seed 24405, the
point-contact rule reported zero wet windows and the transport audit
verified zero aspiration, swallowing and qualifying bouts. The fixed
tip marker reached 0.09101 mm over the 0.06 mm film. The archived bristle
clearances and the articulated lobe geometry separately put both lobe
surfaces inside the film at 2.38 and 2.42 s. The horizontal distance from
each lobe's medial marker to its lowest point is bounded by the lobe's
0.178 mm diameter, keeping both surface points within the food footprint.
At those times the signed opening was −0.00013 and 0.00121 mm, below the
0.005 mm modeled threshold. These two nonconsecutive samples expose a
disagreement between the legacy tip proxy and the physical surface.
They show neither sustained contact nor simultaneous open intake.

`native_labellar_surface_contact` replaces that point proxy with the
two moving ellipsoids in the live taste and intake path. The exterior
contact condition is intersection of either lobe with the same circular
film used for transport. This includes contact at the patch edge where
the lobe's lowest point can sit outside the food. The trace records the
world-space lobe geometry at both ends of a sample and both scorers
recompute surface contact from it. A continuous feeding bout still
requires live feeding output and positive swallow from the active
serving. The aperture and pump models are independent of this change.

The matched three-second rerun with this contact rule reproduced the
body positions, motor outputs and recorded spike counts for the first
119 samples. Surface taste registered at 2.38, 2.42 and 2.46 s. Through
the remaining 0.62 s, the LB3b and LB3c groups emitted 48 and 121 spikes,
respectively, compared with zero in the paired reference. No sample had
wet exterior contact at both edges. Neither arm recruited GNG174,
MN12D, the published MN12V cell, or either MN11 group after 2.38 s.
The aperture admitted no liquid and the live transport audit confirmed
zero swallowing and zero qualifying bouts. Replaying the exact recorded
arrivals into the selected oral groups matched their sampled states
within 1.43 × 10⁻¹³ model units in both arms.

A headless replay reproduced all 150 original body poses and the two
labellar ellipsoids at both sample edges. At 0.1 ms resolution from
2.28 to 2.60 s, physical contact lasted 52.4 ms in total across three
episodes, with a longest episode of 20.3 ms that straddled the 20 ms
coupling boundaries. No lobe collided with the floor. The lobe aperture
never exceeded 1.24 µm in that interval. Decomposing the actual joint
motions across each wet-start sample showed thorax translation and
rotation raised the lower lobe by 15.6, 24.6 and 7.6 µm, respectively.
The net lifts were 18.2, 19.9 and 17.5 µm after neck and mouth movement.

In the fixed-command mechanical control, holding the leg joint targets
from the first wet start extended contact to 149.9 ms. Holding only
the foot adhesion states gave a longest episode of 14.8 ms. Holding
both targets and adhesion from the second wet start gave 117.3 ms.
Holding either earlier, at 2.30 s, gave no contact. Mouth commands were
the original live outputs throughout these replays. The controls identify
how a particular stance contributes to reach and how leg motion can undo
it. They are excluded from all behavior and ingestion scores.

The pinned atlas contains 927 contacts from the labial-nerve LB3b/c
population to GNG042 (Quasimodo) and 782 to ANXXX462a (Clavicle), both
published positioning relays. It contains no direct contacts from those
bristle cells to the scored pharyngeal pump groups. The two GNG042 cells
make 329 contacts onto inhibitory GNG015. In the fly, presynaptic dopamine
can strengthen sucrose-evoked calcium responses at Gr5a terminals while
measured taste spikes stay at the same frequency. The current live model
has no validated gain for this route. The relay recordings test where the
measured taste response stalls before any change to that model.
[Positioning circuit](https://www.repository.cam.ac.uk/bitstreams/083e8179-a073-4ab3-8f32-68391534ff49/download#page=15)
[The effect of hunger on primary sweet neurons](https://doi.org/10.1016/j.cell.2011.12.022)

The published FlyWire IDs cross-reference to the MaleCNS GNG588 pair
for Fdg (12617 and 14321), GNG458 for Foxglove (26344 and 520884),
and DNg60 for Bluebell (11374 and 188947). The pinned atlas predicts
acetylcholine for Fdg and GABA for Foxglove and Bluebell. Fdg makes
185 contacts onto Foxglove and 25 onto Bluebell. Foxglove makes 2,070
contacts onto BDN2 (DNg100) and 101 onto oDN1 (DNg97). Bluebell makes
162 onto BDN2, 69 onto DNa02, and 10 onto DNa01. These routes are already
present in the simulation's graph. The feeding study reports that these
walk-inhibitory neurons operate during feeding, with a separate motor
brake used for grooming. The joint holds above were only mechanical
controls and add no behavioral commands to the native simulation.
[Published FlyWire identifiers](https://doi.org/10.1101/2023.10.01.560401)
[Feeding and grooming halt circuits](https://doi.org/10.1038/s41586-024-07854-7)

The logging-only rerun matched all 150 original body and actuator samples.
Exact arrival replay matched recorded neural states to 3.63 × 10⁻¹³
model units. After first taste, Quasimodo fired 12 spikes and Clavicle
five. GNG015, MN9 and MN4a were silent through the remaining 0.62 s.
The two Fdg cells supplied two spikes to the recorded parent stream,
while both Foxglove cells supplied zero. The one recorded Bluebell
cell was also silent. The opposite Bluebell cell was outside this
capture. No liquid transport or qualifying bouts occurred. This trial
isolates failure to sustain the mouth position and recruit the feeding
walk-off pathway despite measured sweet input.

A second logging-only capture included both members of each halt,
walking and steering pair. All 150 body and actuator rows matched
the preceding capture, and exact arrival replay matched neural states
within 5.12 × 10⁻¹³ model units. From first surface taste at 2.38 s,
Fdg fired two spikes on one side. Both Foxglove cells, both Bluebell
cells and all recorded DNg97, DNg100, DNa01 and DNa02 cells were silent.
The last recorded yaw spike was in the 2.20 s window, but the decoder
still requested 17.97°/s when it processed the first taste window.
The pharyngeal audit verified zero wet intervals, aspiration and
swallowing. In an offline replay with recorded excitatory arrivals
held fixed, omitting inhibitory arrivals gave 27 spikes across
Foxglove and 20 across Bluebell after first taste. This tests the
sensitivity of those cells to the recorded inhibition. It does not
identify which upstream input should change in the live model.

With the same arrivals held fixed, removing the recorded GNG093
inhibition changed Fdg's two spikes to 18. Removing SMP604 inhibition
produced seven Foxglove spikes, and removing both SMP604 and v2LN37
produced 11. Bluebell stayed silent in each single- or two-source
omission among those groups. These are effects of the recorded arrivals
on the selected cells, with all presynaptic spike trains held constant.

A separate 15-group replay used newly computed spikes for connections
within the selected feeding cells and held the rest of the brain to its
recorded inputs. With intact weights it reproduced those cells' exact
spikes and matched their membrane and synapse states within
1.42 × 10⁻¹³ model units. Increasing the 105 direct LB3b/c excitatory
connections by 1.3–1.4 as a sensitivity check raised Quasimodo from 12
to 16 spikes and Clavicle from five to eight or ten. Fdg still fired
twice, and Foxglove, Bluebell, GNG174, MN12V, MN12D, MN11D and MN11V
stayed silent after taste. Even a twofold gain left those groups
unchanged. The calcium measurements motivate testing a sweet-terminal
gain but do not provide a calibrated synaptic multiplier. This partial
replay cannot assess pathways through cells outside the selected set.
[Sweet-terminal calcium measurements](https://www.barnealab.com/_files/ugd/71272d_5118afb0c32c402880741d5e50b75c42.pdf#page=9)

Wei, Lam and Kazama found that ethyl acetate can elicit proboscis
extension. Their direct sensillum recordings used other odors, so
the study provides no ethyl-acetate dose-to-spike calibration for our
dimensionless vinegar plume. A headless replay of two development
trials reproduced all 150 recorded antenna samples per trial and
sampled the same plume at the live mouth markers. Median mouth
concentration was 0.523 before first touch and 0.634 over eight touch
samples in the near-food trial, with overlapping 10th-to-90th
percentile ranges. It was 0.103 in the far trial, which never touched
food. The exposure can precede physical contact.
[Odor-evoked proboscis extension and taste-neuron recordings](https://elifesciences.org/articles/101440)

An offline recurrent replay of the near-food trial tested additional
spikes in 33 verified labial sweet afferents, using the local recorded
mouth plume. The two saturation caps of 10 and 30 Hz were sensitivity
settings. Three draws per cap compared pre-contact-only exposure with
exposure over the full trace. Body motion and inputs from outside the
selected circuit were held to the recording. The intact replay
reproduced the full extension trace exactly. All 12 perturbations
also reproduced it exactly, despite adding 339–1,430 afferent spikes.
One relay, GNG042, fired up to 111 times before first touch versus
two in the replay control. GNG170, GNG174 and the assayed MN12V and
MN12D pump motor groups remained silent throughout. This selected
circuit relayed the extra sensory activity without producing feeding
motor output.

An atlas search found two predicted excitatory GNG197 cells linking
LB3b/c to Bluebell. They receive 156 and 143 sweet contacts and make 47
and 42 contacts onto the respective Bluebell cells. Both GNG197 cells
and the strongest shared ANXXX462b relay were silent after first taste.
The two mapped GNG170 relays into GNG174 were also silent. The recorded
GNG132 relay to Foxglove fired five times. These counts identify where
to measure the indirect pathways in a future capture.

The expanded capture reproduced all 150 earlier body and pump windows
and replayed the exact arrivals to the added oral motor and command
neurons. The two external sweet groups LB3b and LB3c fired 333 and 668
times during the 19 wet windows. GNG170, GNG467, GNG072 and GNG174 were
silent in those windows. GNG099 fired 68 times. With recorded
presynaptic activity held fixed, removing GNG054's negative arrivals
gave six wet MN7 spikes and removing the three largest inhibitory
sources together gave 19. Even omitting all negative arrivals left
GNG174 and MN8 silent during contact. Under the fixed recorded inputs,
inhibition suppressed MN7 and the remaining excitation was insufficient
to recruit GNG174. The omissions were confined to the offline replay.

An isolated 829-cell signed circuit used external taste and bristle
rates reconstructed from the three-second archived floor-collider
trial. The MaleCNS release identifies 10 `dorsal_tpGRN` and 49
`claw_tpGRN` cells with verified labial-nerve entry. A further claw cell
has no assigned entry nerve and received no input. Driving both groups
with a diagnostic 30 Hz pulse in the 15 wet windows produced 9–15 MN12D
spikes across four repeats, compared with 1–4 without peg drive. It
produced zero spikes in the leading MN12V cell. At 60 Hz, MN12V fired
1–2 spikes in all four repeats, after the first MN12D and MN11D spikes.
MN11V stayed silent. The intact graph has one direct signed contact
from the mapped peg cells to GNG174. Direct isolated GNG174 stimulation
did recruit the leading motor. The pulse rates are unmeasured, and
the tested circuit failed to reproduce the natural pump sequence.
Experiments with yeast-responsive taste pegs found effects specific to
yeast, so their rates cannot be inferred from external sucrose receptor
responses. [Taste-peg physiology](https://pmc.ncbi.nlm.nih.gov/articles/PMC5812714/)
[Pump sequence measurements](https://doi.org/10.1038/s41593-026-02412-y)

#### Feedback from the filled chamber

An isolated 923-cell signed circuit tested the effect of driving
accessory pharyngeal mechanoreceptor candidates from the simulated
cibarial chamber's current volume. The 27 mapped cells of types aPhM1,
aPhM2b and aPhM5 all enter the accessory pharyngeal nerve. At an assumed
60 Hz maximum rate, two of four runs transferred liquid, compared with
one of four with no feedback. One run recruited eight leading MN12V
spikes during wet contact. The individual result varied with seed, and
the feedback could only act once activity had expanded the chamber.
The dry control transferred zero liquid. This reduced trial provides
no behavioral evidence and does not calibrate an absolute receptor rate.
[Mechanosensory feedback experiments](https://doi.org/10.7554/eLife.88614)

`native_pharyngeal_stretch_hz` exposes the same candidate volume signal
inside the normal native loop when live pharyngeal transport is enabled.
Only the previous integration window's chamber volume contributes to
the next inputs. The sensor can respond to expansion in air. Aspiration
still requires verified mouth contact and live neural filling activity.
The live audit independently reconstructs the chamber before checking
the rate logged at each sample. The three-second whole-fly candidate
and no-feedback comparison are queued with the presumed 60 Hz gain.

#### Search from outside tarsal reach

The native L1/L2 vision active pilot on development seed 24411 finished
all 300 samples. It emitted no forward drive, never made mouth contact,
and approached no closer than 10.46 mm measured from the head. The
six-second odor-blind pilot also registered zero contact and meals.
Its closest recorded distance was 10.49 mm.

The published Bolt protocerebral neuron mapping spans multiple FlyWire
types. Crosswalking those types to pinned MaleCNS v1.0 gives 32 bilateral
candidates, all annotated cholinergic, with 726 contacts onto DNg100 and
456 onto DNg97. Some atlas types split or merge, so this is a candidate
set. The whole connectome already contains these edges. Among the
examined inputs there were seven wind-to-Bolt two-step paths and one
from the selected odor projection neurons. Input from the examined
visual projection and relay types included 91 two-step paths, with
AN07B004 prominent among the excitatory routes.
[Published FlyWire type mapping](https://github.com/MertErginkaya/DopaMeander/blob/main/DopaMeander_connectivity.R#L81-L86)

The 2,683-cell slice replayed six seconds of odor and wind from the
completed active pilot and had zero spikes in the Bolt candidates,
DNg97 and DNg100 across three repetitions. The odor-only and wind-only
conditions produced the same silence in these groups. A one-second
AN07B004 pulse at 50 Hz produced 27–42 candidate Bolt spikes and zero
DNg97 or DNg100 spikes. A 10 Hz exploratory pulse applied directly to
the Bolt candidates produced 4–13 DNg97 and 19–28 DNg100 spikes. These
off-body comparisons test circuit recruitment. Live activity is being
recorded in a short matched development trial.

Expanding the replay to the full modeled antennal lobe produced 256–271
Bolt-candidate spikes in six seconds with odor and wind. The earlier
diagnostic reset restored source weights after calibration, so those
figures describe the source weights. The basal-odor comparison with
replayed wind produced 232–280 spikes. All nine sensory runs had zero DNg97 and
DNg100 spikes. In the combined condition, their highest voltages at
the ends of sampled windows were −51.99 and −51.89 mV. The generic
spike threshold is −45 mV. The direct 10 Hz Bolt diagnostic generated
308–335 spikes over one second and recruited both descending groups.
These findings distinguish the missing downstream response from silence
in the upstream Bolt population in this expanded subgraph.

In the one-second active whole-fly trial on seed 24411, AN07B004 emitted
49 spikes. All 32 recorded Bolt candidates and both descending walking
groups were silent. Replaying the same 49 spikes into the isolated model
reproduced that result using two allocations of spike times within the
20 ms samples. The mixed whole-fly inputs and exact within-window times
remain unresolved by those replays.

The pinned graph also links midleg tactile and proprioceptive afferents
to Bolt candidates through the ascending AN04B001 and AN07B004 groups.
There are 1,529 annotated mechanical contacts onto the left midleg
AN04B001 and 1,468 onto its right counterpart. Each has 60–99 total
cholinergic contacts to the two AN07B004 cells. The 3,358-cell leg slice
produced 120–122 AN04B001 spikes and 21 AN07B004 spikes in each of the
three repeats of a 50 Hz SNta29 pulse. It produced zero Bolt or
descending walking spikes. The 50 Hz hair-plate pulse produced 20–26
AN04B001 spikes and zero AN07B004 spikes. These exploratory inputs
establish propagation depth for the modeled sensory paths.
[MaleCNS AN04B001 atlas entry](https://reiserlab.org/celltype-explorer-drosophila-male-cns/types/AN04B001.html)

Liessem et al. identified DopaMeander as a dopaminergic pair
whose activation promotes forward walking with more turning.
The published FlyWire type AVLP476 maps to MaleCNS 10898
and 529811. The male atlas has 15,328 annotated outgoing
contacts from the pair. Of those, 122 reach the 21 cells
typed as the FlyWire match AN_AVLP_51, part of MaleCNS
AN10B045. Among the two bound walking types, one direct
contact reaches DNg100. The fast graph loads incoming signed connections to
AVLP476 and omits all outgoing dopamine contacts. The paper
establishes the behavioral effect of activating these cells.
Their postsynaptic receptor-specific effects and time scales
remain unresolved.
[Walking experiments](https://pubmed.ncbi.nlm.nih.gov/42442357/) ·
[Published cell-type crosswalk](https://github.com/MertErginkaya/DopaMeander/blob/main/DopaMeander_connectivity.R#L67-L75)

An observation-only run reproduced all 150 trace windows
of the calibrated seed 24411 trial. Its AVLP476 cells emitted
three and one spikes respectively, and all 31 observed
AN10B045 cells were silent. The selected recurrent circuit
reproduced the exact spike times and matched its recorded
states to within 5.7 × 10⁻¹² model units. Both AVLP078 cells,
which provide the largest number of anatomical inputs to
AVLP476, were silent. With the other recorded inputs fixed,
withholding any of the three largest active inhibitory groups
or all three together yielded four or five AVLP476 spikes.
Withholding all incoming inhibition onto AVLP476 yielded
99 spikes. AN10B045 and the bound walking outputs remained
unchanged in these replays because AVLP476 output has no
fast synaptic representation in the model. The result
distinguishes weak ongoing recruitment from missing
transmission after recruitment.

The pinned MaleCNS graph has 901 GABAergic contacts from
MBON09 onto MBON21. It also connects MBON09 to the two
inhibitory SMP163 cells, which contact DNg97. The largest
complete paths have synapse counts of 81→23, 72→23, 55→11
and 54→11. The pairs share the relay-to-motor contact count
on each side. Neither MBON directly contacts the bound yaw
or forward cells. The observed MBON21 walking-slowdown
phenotype can have additional downstream explanations.
[Walking-initiation preprint](https://pubmed.ncbi.nlm.nih.gov/41332723/) ·
[MBON activation experiments](https://doi.org/10.7554/eLife.90523)

In a 150-window live development run with the default
standing-turn response, 38 of 2,257 Kenyon cells that
connect to MBON09 fired. MBON09 and MBON21 were silent,
SMP163 fired 32 spikes, and DNg97 and DNg100 were silent.
Fixed-input recurrent replay reproduced the recorded spikes
and states within 4.0 × 10⁻¹³ model units. Quadrupling the
recorded Kenyon input to MBON09 in replay caused 71 MBON09
spikes and reduced SMP163 from 32 to 27. Cutting MBON09's
contacts onto SMP163 in that same replay restored the 32
relay spikes. Both walking output types remained silent.
Omitting direct APL inhibition of MBON09 produced four
MBON09 spikes and zero spikes in both walking outputs.
The replay tests only the recorded outside input and does
not estimate the effect of recurrent changes in the wider
sensory circuit or on the moving body.

APL was the largest recorded direct inhibitory input to
MBON09. The fast graph delivers one spike at all outputs
of an APL cell. Experiments find spatially restricted,
graded activity in APL. The public spatial index and the
pinned count graph each give 146 APL contacts onto MBON09,
of which 145 are in the gamma or beta-prime lobe. Using
the two published MaleCNS skeletons and the radius-sensitive
cable estimate from Amin et al., the median fraction of
the recorded excitatory APL input reaching those sites
was 0.128 for body 10540 and 0.147 for body 10977, relative
to the same inputs without attenuation. This calculation
uses the recorded subset of cholinergic afferents only and
does not estimate local voltage or GABA release.
[Localized inhibition measurements](https://doi.org/10.7554/eLife.56954) ·
[MaleCNS data and morphology](https://male-cns.janelia.org/download/)

The 150-window repeat with the calibrated standing-turn
response matched the reference body and neural trace
exactly. There was no mouth contact or food intake. Its
APL median attenuation estimates were 0.131 and 0.147. In
the matching recurrent replay, the 4× Kenyon sensitivity
produced 94 MBON09 spikes, reduced SMP163 from 78 to 67
and left four spikes in each walking group. Omitting
direct APL inhibition produced eight MBON09 spikes and
the same walking output. These results replicate the
effect on the relay and the lack of a walking rescue.

The MaleCNS position index reconciled every pairwise
contact count onto the four bound walking neurons and
the two descending halting neurons with the pinned
flat graph. In the calibrated repeat, 5.3–6.2% of the
modeled inhibitory drive to DNg97 and 10.6–27.7% to
DNg100 came from contacts tagged as axonal. These
percentages weight each contact by its modeled edge
strength and presynaptic spike count. Replaying the
six-cell circuit matched every recorded spike and
sampled states within 2.9 × 10⁻¹³ model units.
Omitting axonal inhibition added one walking spike.
The default-turn arm added zero under the same test.
Omitting the eight largest recorded inhibitory groups
per walking type raised pooled DNg97/DNg100 output
from 8 to 18 spikes in the calibrated arm and from
0 to 3 in the default-turn arm. Omitting all modeled
GABA inhibition gave 61 and 77 walking spikes,
respectively. Omitting all modeled inhibition gave
598 and 311 spikes. The model's inhibition is
distributed and predominantly non-axonal in these
traces. The simulated omissions hold outside spikes
fixed and provide no biological basis for changing
the tested synaptic signs or dropping those inputs.
[Experimental axonal input study](https://pubmed.ncbi.nlm.nih.gov/42063566/)

The native loop applies extension, neck pitch, labellar
abduction and both pharyngeal motor efforts from the last
completed neural window. This aligns their timing with the
walking outputs and avoids applying later spikes to an
earlier part of the body trajectory. The motor and transport
auditors check the applied controls independently. Native
traces record the timing convention and separate requested
from applied abduction. Historical runs and checkpoints
retain their original timing for audit and exact resume.

The 0.1 ms physical replay of the 150-window calibrated
near-food run matched both archived geometry edges in every
window. All four boundary-certified exterior contact windows
had uninterrupted contact at physics cadence. Two inlet
openings between samples lasted 1.8 and 2.0 ms. The two pump
muscles were inactive throughout this run. Relative to the
single-sample encoder, the physics-cadence bristle proxy
recorded lower total input on both sides and found input in
five previously silent windows per side. Replaying the same
recorded feeding requests one window later gave six complete
surface contact windows and 5.0 ms of open-inlet contact.
Neither fixed-command replay moved liquid. These replays do
not test the closed-loop effect of the timing change. The
registered contact and transport criteria still apply.
[Labellar reflex timing experiments](https://doi.org/10.1126/sciadv.aaw5141)

The sequential layout sampler generated fresh development seed 24411
with the first source 10.90 mm away and an initial heading 66.61°
from it. The active and matched odor-blind 30-second trials use the
same place, pose, wind and brain parameters. In the first five seconds
of the active arm, mapped turning output was present and the existing
forward-command group emitted no spikes. The blind arm also had no
forward command across its first five seconds. Both arms were still
running at this checkpoint. The frozen confirmation seeds were excluded.

An additional graph audit found no direct tactile or proprioceptive
leg afferents onto DNg97 or DNg100. Their incoming two-hop paths
include cholinergic AN23B001 to DNg97 and AN10B021 to DNg100. These
routes identify where to examine local mechanical feedback alongside
the walking-neuron recordings. They do not establish a reason to
stimulate either walking output directly.
[Walking-cluster connectivity](https://doi.org/10.1038/s41586-026-10735-w)

A matched short diagnostic changed olfactory terminal gain from the
reference to the existing four-hour hunger model. The state was held
fixed for the trial. Over the first 2.96 s of the trace, DNg97 and
DNg100 generated four and six spikes in the hunger variant. Both
groups were silent in the reference. The current decoder requested
forward drive in 27 samples in the hunger variant. At that checkpoint,
neither arm had moved its antennae appreciably closer to the patch.

Applying the recorded spikes to the same forward decoder offline
with the experimentally identified oDN1 and BDN2 groups (DNg97 and
DNg100) raised peak drive from 0.035 to 0.179 over the first 3.10 s
of that trace. This replays recorded spikes to check the motor
binding. It cannot measure the resulting path. A matched embodied
trial with the two-group readout was started separately.
[Descending walking-command experiments](https://doi.org/10.1038/s41586-024-07854-7)

The completed six-second reference and four-hour hunger trials both
had zero mouth contacts and scored bouts. Hunger yielded 179 nonzero
forward samples, with peak drive 0.03544. Closest antenna-to-source
distances were 10.4861 mm in the reference and 10.4983 mm with hunger.
Both started at approximately 10.5275 mm.

An independent body calibration used the same ground and gait without
food. Over two seconds, fixed symmetric drives of 0, 0.03544, 0.17914,
and 0.43 produced planar displacements of 0.055, 0.104, 3.863, and
11.676 mm, respectively. The measured motor output in the hunger trial
therefore stayed near the resting body's response, even at its peak.
The higher constant setting shows the body can translate when given
enough drive. The calibration uses a prescribed input to characterize
the actuator and contributes no benchmark evidence.

A six-second no-food replay preserved the recorded yaw, head and
proboscis commands and changed only which archived cell IDs supply the
forward decoder. The reference matched all 300 recorded commands and
positions, and ended 0.012 mm from its start. The oDN1/BDN2 readout
yielded peak drive 0.179 and moved 0.326 mm, primarily along its
initial heading. The transient pulses have a much smaller effect than
holding 0.179 for two seconds. This replay measured the body response
with fixed neural input.

The live two-group trial subsequently completed with zero mouth
contacts or verified meals. Net translation was 0.229 mm, net yaw
was 0.136°, and closest antenna-to-food distance was 10.432 mm.

The primary Figure 3j source data give median translational velocities
of 0.247 mm/s in the control, 0.651 mm/s for oDN1 activation, and 2.617
mm/s for BDN2 activation over the authors' 10-second light window.
These are optogenetic measurements without a per-spike rate
calibration. A new independent body sweep measured raw straight-gait
displacement 0.022 mm at bilateral drive 0.05 and 0.420 mm at drive
0.10 over the settled 0.6 s of each trial. A development-only actuator
mapping linearizes this weak-drive response from rest to the 2.617 mm/s
reference and leaves zero drive and higher commands intact. It reads
the existing pooled live output and applies no position or odor input
to the motor mapping. The exact curve is recorded in both new matched
development manifests. Both six-second archives are incomplete. In
their shared 3.2 s prefix the active fly moved 0.474 mm and the
odor-blind fly moved 0.049 mm. Neither touched food. The incomplete
prefix comparison gives no complete trial score.
[Activation study and source data](https://doi.org/10.1038/s41586-024-07854-7)

The same inverse is available in the native readout as
`native_forward_curve`. Its two arrays pair food-free ground speeds
with measured bilateral body commands. It accepts strictly increasing
pairs from zero, preserves zero and requests at or above the measured
anchor, and uses only the live walking-neuron spike history. The
production manifest records the bound walking and steering IDs. The
scorer reconstructs forward and yaw requests from those recorded
spikes, including the forward filter's state across samples. A new
native confirmation run requires both bindings. The native mapping
reproduced every recorded command in the incomplete 160- and
261-sample calibration archives.

Replaying the first 150 live samples of a new sensory development arm
without food also reproduced every body pose and leg request under the
reference mapping. Applying the forward inverse to the same four
recorded walking cells' spike trains raised peak forward request from
0.0614 to 0.1036 and net planar displacement from 0.203 to 0.360 mm.
This measures the body response to a short recorded burst.

A matched three-second development pair on seed 24411 compared the
broad DoOR input with a profile that retained odor responses for the
six glomeruli reported at low vinegar concentration. The filtered
profile kept other receptor groups at their resting rate. Both arms
started 10.90 mm from the first patch and 66.61° off its bearing and
used the same presynaptic draw rule. The six-group and broad arms
produced, respectively, three and seven spikes in DNg97/DNg100 and
moved 0.173 and 0.289 mm along the initial food bearing. Neither
reached or ate the food. The published glomerular pattern guides the
comparison. The simulated plume concentrations were not calibrated
to its ppm measurements.
[Vinegar glomerular responses](https://doi.org/10.1038/nature07983)

In the matched live broad-input comparison, adding only the forward
curve reproduced the first 67 samples exactly. The first difference
was the stronger forward command from the same walking-neuron spikes.
The reference and calibrated arms moved 0.289 and 0.470 mm along
the initial food bearing. Their closest antenna-to-food distances
were 10.191 and 10.040 mm. The calibrated run passed reconstruction of
the forward and yaw requests from the recorded spikes, but both arms
finished without mouth contact or feeding.

An observation-only repeat of the calibrated arm recorded all 1,314
annotated descending neurons. After removing the added spike and rate
columns, every one of its 150 trace rows matched the original. Each of
the two bound forward-walking types fired four spikes. The other
forward or forward-turn candidates DNg75, DNge050, DNp09 and DNa01
fired four, eight, zero and three spikes respectively. The eight
DNge050 spikes fell in a single half-second bin that already contained
seven spikes in the two bound forward types. The DNge129 halting pair
fired 463 spikes across the three seconds, with 71–87 in every half-second
bin. This establishes limited sustained recruitment across the
walking outputs in this development layout.
[Descending neuron identities](https://www.nature.com/articles/s41586-026-10735-w) ·
[Halting pathway](https://pmc.ncbi.nlm.nih.gov/articles/PMC11446846/)

The four-hour development setting acts solely through odor-receptor
release. The four MaleCNS interoceptive SEZ neurons (ISNs) have a
predicted acetylcholine component in the loaded graph. The biological
work also finds dILP3-dependent
ingestion and octopamine production in two of the four cells. Those
signals are outside the model's fast transmitter dynamics.
[MaleCNS ISN annotation](https://reiserlab.github.io/celltype-explorer-drosophila-male-cns/types/ISN.html) ·
[dILP3 in ingestion](https://elifesciences.org/articles/88143) ·
[Octopamine in the AKH pathway](https://doi.org/10.1016/j.neuron.2024.04.035)

Jourjine et al. measured roughly 1 Hz in fed wild-type ISNs and
3.5 Hz after 24 hours of deprivation. An isolated 6,231-cell replay
used the archived odor and wind from the calibrated trial and tested
ISN Poisson inputs at 0, 1, 3.5 and 6 Hz per cell with three matched
draws each. At 3.5 Hz, the four ISNs produced 41–54 total spikes and
the DNd01 group produced 16–28 versus zero without ISN input. Neither
bound walking type, the recorded steering types, nor the selected
proboscis and pump motor groups fired in any arm. The untreated
slice also lacked the full brain's halting activity. The result
characterizes the retained fast circuit in isolation. The effect of
ISN input in the intact brain and a rate for four hours of deprivation
remain unresolved.
[Fed and 24-hour ISN firing measurements](https://escholarship.org/content/qt74p1n6f4/qt74p1n6f4_noSplash_e78f88142ad1e1061e42fc0cf0efa0b2.pdf#page=18)

Tsao et al. found that blocking each of five mushroom-body output
types reduced vinegar-source seeking in males deprived of food for
24 hours. The pinned MaleCNS types are MBON02, MBON11, MBON12, MBON13
and MBON14. The study also measured starvation-dependent changes in
yeast-evoked calcium responses in those cells. Its authors observed
different effects across cell types and odor dilutions, with similar
responses in their presynaptic Kenyon-cell compartments. The live
development test scales only existing excitatory Kenyon contacts to
those five types. The rough calcium ratios define sensitivity
settings for the model. The strength of those synaptic effects for
vinegar and four hours of deprivation remains unknown.
[Vinegar seeking and yeast-odor physiology](https://pmc.ncbi.nlm.nih.gov/articles/PMC5910021/#fig4) ·
[Mushroom-body cell names](https://elifesciences.org/articles/04577/figures)

The observation-only run reproduced all 150 physical and neural
trace windows of the three-second calibrated development trial.
The recurrent replay covered 32 cells and held inputs from the
rest of the brain to their recorded spikes. It reproduced every
intact spike. Scaling the Kenyon-cell inputs increased MBON11
from zero to 16 spikes and MBON14 from 29 to 200. The reduced
gains silenced MBON02's one spike. MBON12 and MBON13 were
silent in every comparison. The recorded relays to walking and
the walking and steering outputs retained their original spikes
within this slice. The intact brain can propagate the changed
signals through additional routes, including mushroom-body feedback.

In the matched whole-brain run, changing 16,766 excitatory
Kenyon-cell connection rows increased MBON11 from zero to nine
spikes and MBON14 from 29 to 158. GNG316 fell from 364 to six
spikes and DNge129 from 463 to 179. Peak proboscis extension
rose from 0.683 to 0.888 and the absolute net turn increased
from 8.69° to 18.79°. Both bound forward types were silent,
compared with eight spikes between them in the reference.
The fly moved 0.388 mm along the initial bearing to food,
compared with 0.470 mm in the reference.
The closest antenna distances were 9.977 and 10.040 mm,
respectively. Both trials had zero mouth contact and zero
meals. The first modified spike window preceded the first
motor and pose changes. All 150 forward and yaw commands
were independently reconstructed from the recorded output.
MBON14 first diverged at 0.02 s and DNge129 at 0.12 s,
before the first mouth motor and pose differences at 0.14 s.
GNG316 first diverged at 0.20 s, after odor readings had
started to differ, so the later relay change can include
body feedback.

The same terminal-gain profile was then tested in the matched
within-reach development layout, which supplies tarsal taste
from the start. Compared with the intact arm, it reduced
peak extension from 0.927 to 0.713 and reduced the sampled
mouth contacts from eight to zero. The independent transport
audit found four wet inlet intervals in the intact arm and
zero in the intervention. Neither arm drew or swallowed
any liquid. The first position difference was in the same
sample as a change in the recorded labellar motor command.
These two matched comparisons show different effects on
extension during search and at the patch, and neither
produced feeding.

The existing 199°/s gain was originally measured on steady turns
after forward walking. It overpredicts weak opposed-stride turns
from rest. At bilateral drive differences of 0.20 and 0.30, measured
settled turn rates averaged 3.42°/s and 6.92°/s over mirrored signs,
versus 39.8°/s and 59.7°/s under the current mapping. One second of
the active development trace contains a signed request of 19.91°
and 0.77° of actual yaw. This identifies a body calibration mismatch.
With positive forward drive of 0.18, the same 0.20 difference
produced 26.19°/s over mirrored signs. The four-second no-food
recorded-command replay matched all 200 positions and motor commands
in its reference. The first measured-pivot inverse increased net yaw
from 0.79° to 25.38° and net translation from 0.012 mm to 0.874 mm.
The live comparison uses the extended measured actuator range and
applies it only when the live forward output is zero. Navigation
and feeding failed in the completed six-second development pair.
The odor-intact and blind arms had zero forward command for all
300 samples, with net yaw of 14.62° and 9.28° and planar
displacement of 0.542 and 0.308 mm, respectively. Both had zero
mouth contacts, verified meals and depleted servings.

The same inverse is available in the normal native motor path as
`native_stationary_yaw_curve`. It interpolates between paired yaw and
drive-difference measurements taken without food, only when the live
forward command is exactly zero. It keeps the sign and preserves zero
yaw for the disconnected control. The trace retains the original neural
turn request, and the audit reconstructs it from the DNa01/DNa02 spike
history before checking the actuated drive. No cue or body position
enters the interpolation.

In independent food-free checks on body seeds 24420 and 24421, the
paired yaw for a magnitude request of 18°/s changed from −0.33 and
0.20°/s to 26.13 and 21.80°/s. All four calibrated directions agreed
with their requests, but the rate overshot and the body translated
0.17–0.34 mm over the measured 0.60 s. These are actuator checks.
They do not establish successful search or feeding on a new layout.

In a separate fixed-command body replay of the approach on development
seed 24405, the reference reproduced the three original mouth-touch
samples. Replaying the same recorded brain commands through the
stationary curve yielded eight mouth-touch samples and four intervals
with contact at both endpoints, up from zero. The replay had no live
feedback to the brain and did not test swallowing.

The matched three-second live comparison on the same development seed
preserved the first 110 trace rows exactly. Its first change was the
bilateral leg command after the live yaw request. First taste came at
2.34 s with the curve and 2.38 s in the reference. The live run matched
the replay's eight surface touches and four wet intervals. The longest
continuous streak verified by that check was 40 ms, against the 400 ms
per-bout requirement. Fdg fired six spikes after taste, compared with
two, and Foxglove fired four, up from zero. Bluebell, GNG174 and the
recorded pump motor groups remained silent. An independent transport
audit reconstructed the calibrated yaw from the recorded brain spikes
and verified zero inlet-wet windows, aspiration, swallowing and bouts.
The near-food setup tests contact and transport. It provides no measure
of search reliability.

An exact body replay reproduced all 150 inlet geometry records in the
calibrated run. On the wet boundaries, the widest recorded opening
was 3.54 µm against the model's 5 µm cutoff. With the recorded joint
targets substituted into the same body poses, the widest projected
opening was 12.51 µm. The inlet still failed the liquid-contact check
at every boundary. This is a fixed-pose sensitivity test. The actuator
could track better, but changing it alone would still leave the inlet
dry at those poses.

After first taste the calibrated trial recorded 119 left and 68 right
bristle spikes across all monitored pathways. Of those, 102 left and
14 right spikes came from cells directly connected to MN7. The exact
replay reproduced 13 left MN7 spikes and zero right MN7 spikes. The
right cells remained silent even with all negative arrivals omitted.
In the pinned MaleCNS graph, ipsilateral bristle-to-MN7 contacts number
202 on the left and five on the right. A separate FlyWire v783 lookup
found 748 and 45 contacts for the mapped CB0762 neurons. Both atlases
therefore show the same direction of asymmetry in this direct pathway.
The independent study's supplementary table confirms the two strong
FlyWire left-side inputs under its own filtering. Neither comparison
establishes whether weaker right-side input reflects biology or
reconstruction and annotation coverage.
[FlyWire v783 connectivity](https://zenodo.org/records/10676866) · [Bristle-to-motor data](https://cdn.elifesciences.org/articles/108044/elife-108044-supp7-v1.xlsx)

The additional pump-entry capture changed only recording and reproduced
all 150 calibrated trace rows. After taste both GNG170 and both GNG174
cells were silent, as was the published MN12V cell. Replaying within
the selected pump-entry and motor cells reproduced their exact spikes
and states within 1.42 × 10⁻¹³ model units. With the rest of the brain's
recorded inputs held fixed, omitting the top two negative sources for
each target group, one at a time or all six together,
did not recruit any of them. Omitting all inhibition yielded five
GNG170 spikes and one MN12V spike, with GNG174 still silent. This
places a bound on what the recorded excitation could do in the
selected circuit. The transport audit again found four exterior-wet
intervals, zero aspiration, and zero swallowed liquid.

A 1.4-fold gain on the recorded external sweet terminals produced
one GNG170 spike, and a twofold gain produced three. GNG174 and MN12V
stayed silent in both cases. The gain was applied only in this offline
replay and did not establish a biologically calibrated correction.

#### Physical contact sampled at the neural timestep

A replay of the archived body commands recovered all 150 pairs of
physical contact boundaries at the original 20 ms cadence. At the
0.1 ms physics cadence the longest uninterrupted exterior wet period
was 64.9 ms. The two intervals with an open, wet inlet lasted 1.8
and 2.0 ms. Neither coincided with live pump output.

The deterministic sensory draw and one-tick spike delay reproduced
every recorded spike for 43 of the 44 sweet and bristle afferents
connected to the selected pump circuit. One sweet cell had an extra
recorded spike and its input was held fixed. Using the same draws with
the 0.1 ms contact readings added 65 sweet-afferent spikes and removed
25 across the reconstructed cells. The corresponding bristle changes
were 41 additions and 66 removals. The intact recurrent replay matched
the recorded spike times and sampled neural state within
1.42 × 10⁻¹³ model units. With the finer sweet input, finer bristle
input, or both, neither GNG170 nor GNG174 fired, and all selected fill
and empty motor cells remained silent. The model still had short,
interrupted mouth contacts. This fixed-body comparison holds the
inputs from the rest of the brain at their recorded values. It leaves
open the effect of finer sensing on the fly's closed-loop posture.

The exact body replay also located every contact loss during the
zero-forward pivot. At all four exits the lowest labellar points
were still within 0.83 mm of the center of the 1.5 mm patch, and
the entire mouth surface was above the liquid film. In the last
5 ms before each loss, vertical torso translation raised the lowest
lobe by 16.5, 28.7, 12.6, and 6.9 µm, respectively. It was also the
largest upward contribution over the 1 ms and 10 ms comparisons.
In the replay with feeding commands delayed one window, torso lift
dominated the first two losses and proboscis retraction dominated
the last two over the 5 ms comparison. These are kinematic
decompositions of the archived motion.

The reverse leg trajectory was originally fitted at drive amplitude
0.43 and scaled in joint space. At amplitude 0.20 the vertical
foot-target error across six legs and 192 phases was 4.83 µm RMS,
with a maximum positive error of 25.25 µm. A fixed-command body
replay instead interpolated fits calculated at eight positive
amplitudes. Over 2.30–2.60 s, the torso's peak-to-peak vertical
motion decreased from 129.5 to 122.1 µm and yaw changed from
2.69° to 2.55°. The longest contact increased from 64.9 to
66.8 ms, and both versions still lost contact four times. The
off-amplitude reflection error accounts for little of the loss
on this trace. The replay used the same neural recordings
and supplied no food information to the gait controller.

#### A missing recurrent path for sustained walking

Lanz et al. found that slow recurrent excitation from PFG to
hDeltaK stabilizes odor-guided runs, while inhibitory inputs
also shape when the circuit sustains activity. In the MaleCNS
v1.0 anatomy, all 18 PFG cells have an unclear fast transmitter.
The baseline loader therefore drops their outgoing edges.
That removes 4,790 annotated PFG-to-hDeltaK synapses across 136
rows, while leaving 2,846 fast cholinergic contacts in the reverse
direction. The recent physiological work makes this a specific
candidate for a missing model component, alongside the gait limits
above. [Measured recurrent circuit](https://doi.org/10.1038/s41586-026-11144-9)

The isolated six-second development variant restores only those
PFG-to-hDeltaK edges. They transmit actual presynaptic spikes with
the native delay, 40 ms rise and 1.5625 s decay. Equal integrated
current per contact as the existing fast synapses is an explicit
model assumption. It uses the same arena, sensory mappings and
motor readout as the completed short hunger reference. On a small
synthetic graph, the extension with no installed edges reproduced
the reference spikes and membrane state exactly. An installed
edge produced the intended rise and decay and survived a state
restore exactly. The full closed-loop comparison is pending.

Four simultaneous development runs stopped before completion with
Windows allocation errors. After the failures, the host reported
25.21 GiB available physical memory and 13.78 GiB available commit.
The scheduler now uses both limits on Windows. The MaleCNS loader
fills final signed arrays directly in source order, and the new
slow-synapse development trial uses a one-process limit.
The four partial development traces remain archived.

The native model used by the turning trials contains 24,559,135
signed connections. A 12-million-connection allocation test
compared the previous dense setup with a stable source grouping,
32-bit edge indices, in-place synchronization in bounded blocks
and sparse weight calibration. The incremental peak Windows
commit above the input arrays fell from 599.0 to 376.4 MiB.
The edge targets, row pointers, weights and weight checkpoint
hashes matched exactly. The result measures graph setup and
calibration allocations on synthetic connections. A 12 GiB
development preflight now permits one worker under the same
shared lock, with the existing 16 GiB default for other callers.

An isolated 78-cell circuit test used four-second presynaptic pulses
and kept the graph's existing fast excitation and inhibition. With an
assumed 40 Hz Poisson input to PFG, the slow PFG connection produced
148 hDeltaK spikes in the four seconds after pulse offset, compared
with zero in the fast-only circuit. Direct FB6A/D pulses still left
hDeltaK inhibited with only the slow PFG connection restored.
Adding a parallel slow FB6A/D input using the same kinetics and
assumed current per contact yielded two hDeltaK spikes after the
40 Hz pulse and 606 after the 80 Hz pulse, compared with zero at
both rates in the fast-only circuit. The comparison exercises the
reported slow excitation alongside the existing fast inhibition.
The selected stimulus rates and per-contact current are diagnostic
parameters. The slice has no body, simulated odor, or meal score.
The whole-fly odor-intact and odor-blind development comparison
uses only endogenous spikes and is queued under the one-process
memory limit. [Measured circuit responses](https://doi.org/10.1038/s41586-026-11144-9)

#### Recorded commands through the walking circuit

The three left front-leg interneurons in the most frequent MaleCNS
pruning result of Pugliese et al. all map directly to the pinned
v1.0 dataset. An isolated signed graph retained those cells, both
pairs of DNg100 and DNg97 descending neurons, and 66 annotated
left foreleg motor neurons. The native solver replayed exactly the
ten DNg100 and six DNg97 spikes across the six seconds of the
four-hour hunger development trace. Their within-window timing
was inferred from recorded 20 ms counts and tested at two
placements in each interval. Both placements yielded two motor
spikes and no sustained motor output. A direct isolated 50 Hz
Poisson input to the left DNg100 produced 45 motor spikes and one
motor cell with a 12.75 Hz spectral peak. The published work
tested broader leg motor pools and examined optogenetic walking
in live flies. This comparison shows sparse
recruitment by the recorded descending signal in this slice.
[Walking circuit study](https://doi.org/10.1038/s41586-026-11195-y)

The native development configuration supplied odor, wind and contact
senses and had compound-eye input disabled. A scan of the pinned MaleCNS
connectome found routes from LPC1 and LLPC3 through PLP300m to DNg100,
and from LC31a through PVLP137 to DNg100 and DNg97. In a signed
isolated graph, one second of diagnostic 10 Hz Poisson input per
LPC1 and LLPC3 cell gave 114 PLP300m, 80 DNg100 and 3 DNg97 spikes.
Input at the same rate per LC31a cell gave 25 PVLP137, 42 DNg100 and
15 DNg97 spikes. The slice produced zero spikes in these groups without
input. The diagnostic pulses establish recruitment downstream of the
visual projection cells. They give no estimate of the rates a real
scene produces. [DNg100 annotations](https://reiserlab.github.io/celltype-explorer-drosophila-male-cns/types/DNg100.html)
[Visual column anatomy](https://doi.org/10.1038/s41586-025-08746-0)

`scripts/build_malecns_eye_map.py` registers the 3,534 annotated L1/L2
cells from the pinned dataset to the simulated compound eyes. The 876
left and 892 right lamina columns map to 678 and 685 of the 721 facets
in each eye. The median registration distance is 0.39 and 0.38 facet
spacings respectively. The opt-in development encoder samples the
rendered brightness at each assigned facet. It drives the mapped cells
by positive dark contrast relative to their own eye, with zero input
under uniform illumination. The spatial registration and the conversion
to input rate are model approximations. In the offscreen sensory check
of the 24411 arena, 1,757 of 3,534 mapped cells received an input of at
least 5 Hz at spawn and the peak assigned rate was 24.26 Hz. A uniform
image produced zero input. This was a sensory check without neural or
behavior scoring. The matched whole-fly development trial will test
whether those inputs recruit the descending neurons during search.
[MaleCNS eye coordinates](https://github.com/reiserlab/male-drosophila-visual-system-connectome-code/blob/main/docs/coordinate-systems.md)

Eleven rendered eye samples from the native development spawn were
replayed through a 52,410-cell signed optic slice with 2,411,539
connections. The two lamina groups produced 3,907 and 3,932 spikes.
Tm1 and Tm2 produced 1,070 and 1,186 spikes respectively. T4, T5,
the tested projection and central relay groups, and the walking
commands remained silent. L2 alone reproduced early medulla recruitment.
Uniform illumination produced zero spikes. The replay is limited to
the short start-of-trial view and the connections retained in the
slice. The PFG-only whole-fly development trial also finished its six
seconds with zero physical mouth contacts and zero meals. The fly's
closest antenna distance remained 10.50 mm from the food center.

The opt-in `--include-l3` map adds 892 annotated right-eye L3 columns
and 863 inferred left-eye columns while preserving all 3,534 original
L1/L2 assignments. The inference chooses the annotated same-eye Tm9
column with a majority of an L3 cell's outgoing synapses to Tm9. It
matched 877 of 887 eligible right-eye annotations exactly. L3 connects
to the dark-edge motion pathway through Tm9. This is a spatial mapping
check. It supplies no evidence for a physiological firing rate.
[L3 and the OFF-motion pathway](https://pmc.ncbi.nlm.nih.gov/articles/PMC4031294/)

In a replay of the same 11 physical frames with L3 enabled, the L3
cells fired 3,844 times in the isolated graph. The projection, central relay and
walking-command groups remained silent. L3-only input produced two
Tm9 spikes and no T5 spikes. Uniform illumination produced zero spikes.
Both sensor configurations use the same instantaneous contrast encoder,
including the L3 approximation. These results leave visual motion and
luminance adaptation unresolved.

The combined slow-PFG and FB6A/D active body trial also finished six
seconds with zero mouth contacts and zero meals. Its trace recorded
six DNg97 spikes, ten DNg100 spikes, and zero hDeltaK or PFG spikes.
The largest negative weighted input totals to DNg100 came from DNge129
and GNG031. The totals are presynaptic counts weighted by signed contacts
and omit timing and integration. The matching blind trial also finished
six seconds with no physical mouth contacts, no verified feeding, and
no DNg97 or DNg100 spikes. DNge129 contributed to DNg100 in 227 of 300
samples in the active trial and 215 of 300 samples in the blind trial.
This is the G129 halting-pathway cell identified by the FlyBase annotation.
The input responsible for its sustained recruitment remains unresolved.
[Halting circuit](https://pmc.ncbi.nlm.nih.gov/articles/PMC11446846/)

In both later one-second whole-CNS observations, GNG316 supplied the
largest recorded positive weighted input to DNge129. MaleCNS has four
neuron-pair connections here with 883 cholinergic contacts in total.
The odor-enabled trace recorded its first DNge129 spike before the first
GNG316 spike. The relay can contribute to ongoing inhibition while the
first DNge129 spike has another source. The two archives have different
code fingerprints. [GNG316 atlas](https://reiserlab.github.io/celltype-explorer-drosophila-male-cns/types/GNG316.html)

In a signed 512-neuron slice, reproducing the archived GNG316 spike counts
in two plausible within-window timings generated 54–64 DNge129 spikes
from the odor-enabled recording and 102–107 from the odor-blind one.
With identical diagnostic visual pulses, DNg100 fired 88 times in the
reference. Its count fell to 61–62 or 39–45 when the corresponding
GNG316 recording was added. Omitting only the four relay connections in
the isolated diagnostic returned the counts to 79–88. The link omission
was confined to the slice. In a separate 6,190-neuron replay, the archived
antennal-lobe and hunger gains were applied after each diagnostic reset.
One second of reconstructed odor and wind produced no GNG316, DNge129,
or walking-command spikes in that slice. The whole-CNS source of the
GNG316 activity still needs to be identified.

The full-CNS replay of the first 0.30 s of odor-intact development seed
24411 reproduced the archived per-cell 20 ms spike counts exactly in
the monitored groups. Each arm started from identical brain state and
replayed the same archived pose. The following counts show how the
reconstructed sensory streams affected those groups.

| Replayed input | GNG316 | DNge129 | GNG031 | DNg97 | DNg100 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recorded odor and wind | 3 | 8 | 0 | 0 | 0 |
| Recorded odor alone | 0 | 1 | 0 | 0 | 3 |
| Recorded wind and resting odor-receptor rates | 23 | 31 | 36 | 0 | 0 |
| Resting odor-receptor rates alone | 2 | 5 | 0 | 2 | 4 |

In a separate dose sweep from the same starting state, multiplying the
wind-coded rates by 0.25, 0.50 or 0.75 yielded 6, 9 and 33 DNge129
spikes and 4, 2 and 2 DNg100 spikes, respectively. This establishes
brain sensitivity to the modeled wind stream at this pose. Absolute
wind-receptor rates are still uncalibrated, and the replay supplies no
closed-loop walking result. The native confirmation settings remain
unchanged.

The optic slice was instrumented to measure voltage as well as spikes.
The physical eye replay produced a maximum T5 sample-end rise of 2.85 mV
and at least one sample-end rise over 1 mV in 289 T5 cells. The highest
sample-end rise for either moving grating was 4.14 mV, below the model's
7 mV rest-to-threshold difference. Average rectified voltage showed little
separation between opposing motions by T5 subtype. Uniform illumination
gave zero spikes and zero voltage change.

A passive reference calculation used the published model's visual
input filters and ten-compartment geometry, with implicit Euler in
place of the authors' NEURON solver. The steady voltage ranges for
opposing 1 Hz gratings were 1.84 and 3.37 mV with graded Tm2 and Tm9
inputs. That comparison measures a modeled voltage response.
[Graded T5 model](https://pmc.ncbi.nlm.nih.gov/articles/PMC8371135/)

An independent frequency-domain calculation retained 9,434 native
lamina-to-medulla connections and 116,403 excitatory contacts from
Tm1, Tm2 and Tm9 into 6,719 T5 cells. With shared timing, the two
directions gave identical input modulation magnitudes. With the
published distinct temporal filters at 4 Hz, the median signed
preference index was −0.026 and −0.038 for left and right T5a, and
+0.028 and +0.038 for T5b, on the anterior axis. The calculation
measures excitatory input modulation and omits CT1 inhibition and
Tm4. It has no embodied motor output or feeding score.
[Temporal filter implementation](https://github.com/silieslab/RamosTraslosheros_Silies_2021/tree/e2f9196d7adee26a15719d1295f9beff337a4433)

A separate time-domain replay applied the same filters causally at
10 ms intervals through those signed lamina and medulla connections
and added a passive 20 ms T5 membrane. It reproduced the frequency
calculation to within 4.8 × 10⁻¹⁶ in the median direction index.
Uniform input produced zero output. The result identifies a direction
signal carried by the native anatomy when cell types have distinct
temporal responses. The model was evaluated offline.

The two recorded search trajectories were then replayed with a separate
offscreen eye renderer. Positions and heading matched the original
trace at every sample. Showing and hiding the food at each unchanged
pose isolated its effect on the retinal image. The food changed
at least one left-eye facet in all 300 samples of each replay. Ten
active-arm facets and nine blind-arm facets exceeded a 5% luminance
change at some point. No right-eye facet crossed that threshold.
The causal graded replay estimated that the mean absolute food-only
change across 6,718 connected T5 cells was 2.1% of the visual change
from the moving body in the active trajectory and 1.6% in the blind
trajectory. The peak food-only changes were 40% and 45% of the
strongest body-motion changes respectively. These comparisons use
normalized input-model units. They show a spatially localized food
signal mixed with larger background changes.

The opt-in `native_lamina_temporal` encoder uses the high-luminance L1
and L2 brief-flash voltage recordings from Pang et al. It subtracts
the preflash baseline, interpolates to 20 ms, and removes the extra
quarter interval of the 25 ms flash with causal deconvolution. The
separate light and dark kernels share each cell type's peak positive
dark response as the normalization. When the eye map includes L3, the
encoder uses the published 80 ms L3 model time constant. The input for
each mapped cell comes from its own rendered facet and eye. The encoder
initializes at the first frame's steady state and rectifies voltage to
model input rates. [Flash recordings](https://doi.org/10.5061/dryad.ngf1vhj4c)
[Response arrays](https://github.com/ClandininLab/L1L2-recurrent-feedback/tree/main/computational-model/data)
[L3 model](https://pmc.ncbi.nlm.nih.gov/articles/PMC3806040/)

In the 300-frame odor-intact eye replay, the filter reduced the mean
modeled L1 and L2 input from about 10 Hz each to 0.0065 and 0.086 Hz.
Showing the same frames with and without food yielded localized peak
differences of 19.78 and 17.92 Hz in L1 and L2, respectively. The
mean absolute differences across facets and time were 0.00019 and
0.00239 Hz. This tests the sensory encoder and shows that the filter
attenuates most of the static signal, including much of the visible
food signal.

The matched whole-CNS development trials replayed the same 24411 spawn
for one second with the same source fingerprint. The temporal encoder
elicited two DNg100 spikes and a peak normalized forward command of
0.041. The static encoder elicited zero DNg100 spikes and zero forward
command. Both flies displaced less than 0.07 mm and stayed over
10.50 mm from the food by the closest antenna measurement. Both scored
zero mouth contacts and zero meals. The brief comparison identifies an
effect on motor recruitment at this start without establishing search
or feeding performance.

On fresh development seed 24412, both arms started 120.86° from the first
patch bearing and completed 150 samples over three seconds. Both recorded
positive odor at one or both antennae in every sample. The temporal arm
recorded one DNg97 and two DNg100 spikes. The instantaneous arm recorded
one DNg97 spike and zero DNg100 spikes. Their peak normalized forward
commands were 0.0614 and 0.0205, respectively. Each fly ended less than
0.04 mm from its first recorded horizontal position, and neither antenna
came within 12.18 mm of the food. Both arms scored zero mouth contacts
and zero meals. The manifests matched in source fingerprint and settings
apart from the vision encoder. The temporal change increased peak drive
in this short diagnostic, and both arms failed to initiate sustained
walking toward food. No held-out layout was used.

In the replay of the first two seconds of the original search,
only three right-midleg windows in the odor-intact arm crossed
50°/s in either direction after the first 0.2 s. Neither midleg
in the blind arm crossed that speed after settling. This uses
the 20 ms body samples and a diagnostic velocity threshold from
a foreleg study. It leaves open the extent of tonic input from
position-sensitive claws, which remains distinct from the
movement-sensitive hooks in behaving flies.
[Leg feedback recordings](https://doi.org/10.1038/s41586-025-09554-2)

The pinned MaleCNS graph contains 89 SNpp50/51 candidates with midleg or
hindleg nerve entry. Eighty-eight carry a proprioceptive annotation and
one is listed as unknown sensory. No candidate made a direct connection
to the mapped DNg97 or DNg100 walking cells. In the left midleg, SNpp50
has eight contacts to an excitatory AN10B021 relay with 14 and 11 contacts
to two DNg100 cells. The candidate groups also have routes through
inhibitory relays to DNg100 and DNg97. The connection signs alone cannot
predict whether normal joint feedback helps initiate walking. The sensor
mapping, joint-angle response and closed-loop effect remain unverified.

An isolated 6,456-cell graph replayed the first 100 joint-angle samples
from the recorded 24411 body with its archived odor and wind. Both possible
assignments of flexion and extension to SNpp50/51 used the previous body
sample, a reference angle of 80°, and linear diagnostic ramps to an assumed
60 Hz endpoint. Each repeat with SNpp50 mapped to flexion produced
1,428–1,480 receptor spikes. SNpp51 as flexion produced 654–667. The relay
AN10B021 and walking cells DNg97 and DNg100 stayed silent across both
assignments, the no-feedback controls, and the odor-removed replays.
An imposed 50 Hz pulse to AN10B021 produced 30 and 45 relay spikes in two
repeats and zero DNg97 or DNg100 spikes. These are isolated sensitivity
tests. Natural midleg and hindleg rate curves and activity in the omitted
inputs to the walking circuit remain unresolved.
[Joint-angle recordings](https://doi.org/10.1016/j.neuron.2018.09.009)

In the full 24412 vision traces, every DNg97 and DNg100 spike occurred in
the same 20 ms sample starting at 0.40 s. DNge129 contributed the largest
negative weighted spike total to DNg100 in both arms, followed by GNG127
and AN00A006. GNG127 and AN00A006 were also the two largest negative
contributors to DNg97. AN10B021 contributed zero logged excitation to
DNg100. These totals pool presynaptic events and do not measure their
effect at threshold. A new recording captured the first 0.80 s of the
temporal arm. All 40 sampled body positions, neural motor outputs and
readout counts matched the original. Replaying the direct arriving
spikes reproduced all three recorded walking-cell spikes and sampled
states within 8.53 × 10⁻¹⁴ model units. Omitting DNge129 inhibition alone
raised the DNg100 peak sampled voltage from −54.235 mV to −47.992 mV
without increasing its two spikes. Omitting the four largest tested
inhibitory groups together increased DNg97 and DNg100 counts from
1 and 2 to 2 and 4. With all direct inhibition withheld, counts rose to
36 and 18. These are fixed-input replays of the walking cells. They show
that the recorded excitation could drive both cells when released from
distributed inhibition. They do not identify a physiological mechanism
that releases that inhibition during foraging.

#### Foreleg proprioception candidate

Oh et al. found that foreleg CxHP8 was required for the observed
enhancement of taste-driven extension by yeast odor. Pratt et al.
measured stronger CxHP8 calcium responses near the anterior limits of
coxa rotation and adduction. They traced the foreleg axons through
the ventral prothoracic nerve. The BANC supplement lists eight CoHP8
annotations per side in that nerve and nine additional CoHP8 labels
in the prothoracic leg nerve. MaleCNS v1.0 lists seven left and five
right SNpp45 cells in the ventral prothoracic nerve. The cross-dataset
match for one of the extra BANC labels in the prothoracic leg nerve
points to an untyped MaleCNS hair-plate cell in another nerve. The
crosswalk therefore does not establish a one-to-one population map.
The 12 candidate cells have no direct edges to the tested extension,
pump, or CvN7 motor groups. An excitatory two-hop route through
AN10B009 aggregates six upstream candidate synapses and one outgoing
synapse to MN11D. The larger downstream projection from that relay
is to the GNG120 extension pathway, with 170 synapses. These counts
identify a route to test. Functional recruitment from physical joint
motion remains unverified.
[Feeding experiment](https://pmc.ncbi.nlm.nih.gov/articles/PMC7896327/)
[Coxa physiology](https://doi.org/10.1038/s41467-026-69333-z)
[BANC data](https://doi.org/10.7910/DVN/7WTH1N)

#### Forward activity across the 30-second development trial

The active 24411 development trial completed 1,500 windows. The
thorax traveled 24.19 mm along its planar path and ended 1.15 mm
from the start. The nearest antenna stayed at least 9.36 mm from
the food. Neither mouth contact nor consumption occurred. DNg97
and DNg100 produced nine and ten spikes respectively. The last
spike in each group occurred in the 6.66 s input window. From 10 to
30 s the applied forward component never exceeded 0.00001 drive,
while the bilateral turn difference did in 594 of 1,000 windows.
The frozen-source matched odor-blind development arm also finished
with neither mouth contact nor consumption. A projection of each
measured displacement onto the midpoint body heading shows that
18.42 of the active fly's 18.66 mm of planar travel from 10 to 30 s
occurred during pivot commands. Its signed forward displacement
summed to −1.19 mm during those pivot windows. The blind fly covered
12.61 of 13.38 mm during pivots. Total path length substantially
overstates forward travel in both traces.

#### Reverse commands and gait direction changes

The reflected-stride adapter can switch which path it uses in one
0.1 ms physics step even while the CPG amplitude is still decaying.
A body-only replay first reproduced the archived poses and yaw exactly.
Over six archived seconds, the largest joint target change at a
direction switch was 0.0709 rad. Applying the existing gait amplitude
response separately to the forward and reflected components reduced
the largest switch change to 0.00153 rad. Signed forward displacement
changed from 0.921 to 0.907 mm and yaw from 11.14° to 11.10°. In the
current three-second wide and near-food reference traces, switch jumps
were already below 0.00033 rad and both pose trajectories changed
negligibly. The replay supports keeping the current stride adapter
while investigating the missing forward command.

The four identified moonwalker descending neurons (MDNs) produced
240 spikes in the current wide-heading thorax-frame trial and 392 in
the head-plane trial over three seconds. All four first spiked at
0.08 s. Their 200 ms peak rates ranged from 55 to 70 Hz in the
thorax-frame trial and 60 to 90 Hz in the head-plane trial. In live
flies, MDNs help implement backward walking. The present body receives
forward and steering commands but has no actuator binding for MDN.
The pinned atlas lists 463 MDN contacts to the two identified LBL40
cells, plus connections to AN00A006 and DNg64, which provide signed
inhibitory input to the measured forward cells.
[Backward motor circuit](https://doi.org/10.1038/s41467-020-19936-x)

A whole-CNS fixed-input replay reproduced all archived readout counts
in the first 60 windows of the thorax-frame trial. Removing only the
nine MDN-to-AN00A006/DNg64 graph edges reduced AN00A006 from 37 to 6
spikes and DNg64 from 31 to zero. LBL40 changed from 90 to 89 spikes.
Both forward-readout groups remained silent in both arms. MDN
recruitment therefore contributes to those inhibitory cells in this
recorded interval, and removing those inputs alone did not recover
forward firing. This diagnostic changed no embodied settings, and the
current body still has no verified MDN-controlled backward gait.

#### Spike-frequency adaptation in recorded circuits

Two recurrent replays started from the recorded search and
near-food traces. Their intact cases reproduced every recorded
spike before raising the threshold of each simulated neuron after
its own spikes. At 0.05 mV per spike with 0.2 s decay, search-trace
DNge129 and SMP163 fell from 463 and 78 spikes to 448 and 76.
DNg97 fell from four to three and DNg100 stayed at four. In the
near-food capture, GNG116 fell from 210 to 200 spikes and MN7
from 40 to 39. The fill and empty motor neurons stayed silent.
Increasing the threshold jump to 0.10 and 0.20 mV further reduced
several active inhibitory groups and still produced no increase in
the forward or pump outputs. The 0.05 mV setting comes from a
separate simulation and has no cell-specific calibration here.
The recorded inputs from outside each slice and all body motion
were held fixed. [Adaptation model](https://elichen.github.io/fly-brain/index.html)

#### Descending recruitment of the published leg circuit

An offline replay recovered the first parameter set from the
authors' MaleCNS walking-circuit checkpoint. The published signed
connections uniquely identified the front-left E1, E2 and I2
neurons in the archived weight matrix. The replay retained the
three-cell circuit and the checkpoint's 130 leg motor neurons.
It used archived gain, threshold, rate limit and time constants.
With the observed DNg100 rates alone, seven motor cells exceeded
5 Hz at some point over 105 ms, and output decayed to zero.
With the recorded descending inputs to the three interneurons,
17 motor cells exceeded 5 Hz and at least one did so during
2.57 of the 3.00 s. Removing DNg97 and DNg100 from that replay
retained 2.56 s of activity and 14 motor cells above 5 Hz.
The peak motor rate was 117.25 Hz in both comparisons. The
direct descending inputs to the three interneurons used pinned
MaleCNS v1.0 weights with 20 ms recorded counts. Direct input
to the motor pool was retained only for the identified DNg100.
This establishes alternative neural recruitment in an isolated
rate model. It leaves agonist-antagonist coordination, stable
gait and closed-loop behavior unverified.
[Walking circuit study](https://doi.org/10.1038/s41586-026-11195-y) ·
[Authors' checkpoint archive](https://zenodo.org/records/22260924)

DNge012, DNge027 and the grooming-related DNg62 contributed the
largest direct excitatory weighted spike counts to E1. Removing
the recorded DNg12 and DNg62 groups still left 2.54 s with a motor
cell above 5 Hz. That result does not assign a walking function
to the remaining active neurons. The full CNS still needs a
direct leg motor recording to distinguish this reduced model's
recruitment from the activity in the live simulation.

#### Exact eligibility check in the full CNS solver

A prototype cached the first tick when each cell can fire or
receive input within its current coupling window. The comparison
ran both kernels from the same state and sensory input for the
first 0.4 s of a live development fly with the full pinned
connectome. At every window the checkpoint arrays, all recorded
spike times and returned readouts matched exactly. Over the 18
warmed windows, the reference used 24.52 CPU seconds and the
prototype 21.53 CPU seconds, a 12.2% reduction. Total wall times
for the calls were 24.56 and 21.66 seconds. This is a startup
measurement with full-spike instrumentation. The trial runner
still uses the reference solver.

#### Live leg motor output and body load

The matched 30-second odor-blind development trial for seed 24411 also
completed. Both arms used the same source and input configuration apart
from the assigned arm and odor disconnection. Neither arm made oral
contact or finished a serving. Closest antenna-midpoint distances were
9.36 mm with odor and 9.83 mm without. The last DNg97/DNg100 spikes were
at 6.66 s with odor and 7.82 s without. This single matched seed establishes
that late loss of forward drive also occurs with odor input disconnected.

In the completed thirty-second active development trace, the antennae
continued recording odor after the forward-readout cells stopped
spiking. The mean of the larger of the two antenna concentrations was
0.139 at 10–20 s and 0.109 at 20–30 s in the simulator's plume units.
The two recorded DM1 lateral projection neurons together fired 2,103
and 1,858 times in those intervals. All 18 recorded homologues of the
published leg rhythm cells had spikes in 295 of 500 windows and 176
of 500 windows, respectively, counting a window when any cell fired.
The active front-left E1/E2/I2 counts were 135/136/47 and 48/48/8.
The current actuator takes forward commands from DNg97/DNg100 and has
no input from those thoracic cells. Their continued firing identifies
activity outside the current readout. It leaves sustained step timing
and effective forward torque unverified. In a descriptive 5–20 Hz
screen of the first 20 s, the most coherent bands for the two front
excitatory pairs were within 4° of left–right synchrony. Counting their
spikes as forward drive would bypass the unresolved leg coordination.

The three-second development capture of seed 24411 added recordings
for 369 identified leg motor neurons. All 150 previously recorded body
and neural samples matched exactly after removing the added readouts.
The crosswalk assigned 188 cells to candidate joint actions. An
anatomical-name check found 19 spikes across the 15 left foreleg tibia
flexors and zero across the 14 right foreleg tibia flexors. The two
named extensors per foreleg fired 110 times on the left and 52 times on
the right. The broad right extension annotation also counted a
tergopleural promotor, which the anatomical-name check excludes.

A body-only replay of those same commands preserved position and yaw
at every sample. Sampling at the 0.1 ms physics step gave 49.80 and
50.22 µN·mm·s of foreleg knee-flexion actuator impulse on the left and
right over the three-second trace. This measures what the existing
position servos supplied. The record gives no estimate of the force
produced by unmapped motor units. It also cannot determine how much
of the servo load a new direct motor interface would need to replace.

A separate food-free stance test isolated the effect of FlyGym's
foot adhesion. At gains of 40, 10 and 0 µN per attached foot, mean
right foreleg knee-flexion servo torque was 15.34, 4.32 and 0.91
µN·mm. Fly body weight was 10.05 µN. The fly stayed upright at all
three gains. The no-adhesion stance was 0.012 mm lower than stock.
This identifies the stock adhesion load as the main reason for the
large static knee torque and supersedes treating it as the torque
the biological flexor pathway must supply on level ground.

In the food-free movement check, the 10 µN gain kept straight speed
within 2% of stock at bilateral drives 0.10 and 0.30. For the opposed
±0.20 commands, yaw was +13.92 and −24.86°/s versus the stock +14.06
and −28.80°/s. With no adhesion, the weak straight speed dropped to
0.28 mm/s from 0.68 mm/s, and both turns slowed. The 10 µN setting
therefore provides a diagnostic for lower leg loading with most of
the existing actuator response intact. The comparison held every
movement command fixed and used no food.

The matched three-second live 24411 test then changed adhesion from
40 to 10 µN after normal warmup. The source, scene and first brain
output matched the archived 40 µN trace. The lower-adhesion fly
recorded no spikes in either forward-readout group and zero applied
forward windows, compared with four spikes per group and 82 forward
windows at stock. Closest approach worsened from 10.04 to 10.33 mm.
Neither arm touched the food or fed. This closes the lower-adhesion
change as a foraging repair on the tested seed.

The pinned atlas identifies twelve SNpp53 trochanteral campaniform
afferents, two per leg. Their 129 direct edges to the leg motor pool
include ten contacts onto the right foreleg tibia flexor `810098`.
In a reduced graph, prescribed 400 ms receptor pulses at 20, 60 and
120 Hz caused no named front knee motor to spike in three repeats
per condition. Adding 64 signed central relays on short routes to
those motors and identified walking rhythm cells produced no target
spikes either. The strongest condition took `810098` to a peak sampled
voltage of −49.25 mV. The result measures recruitment in a reduced
graph and leaves closed-loop load feedback untested. No stimulated
trial enters the foraging benchmark.
[Trochanter load afferents and motor targets](https://doi.org/10.1016/j.cell.2020.12.013)

#### Coverage of the modeled wind input

The pinned MaleCNS graph has 51,746 versus 9,795 outgoing contacts
from annotated left versus right JO-C, and 276,123 versus 126,799 from
JO-E. Forty-nine of the 95 unassigned right Johnston's organ cells
have no outgoing edge in the released graph. All 95 account for 3,422
outgoing contacts in total. Most of the contact deficit therefore
cannot be repaired by assigning zones to the existing untyped rows.
An exploratory two-view connectivity classifier proposed two right
JO-E candidates at settings that made no accepted C/E errors on
known rows. Those candidates account for only 722 contacts. The
independent FlyWire v783 export has near-equal JO-E totals, 26,321
versus 25,949, and its JO-C totals favor the right. The same gross
left skew is absent from that export. Export totals differ in scale
and coverage. The comparison does not specify a physiological rate
correction for MaleCNS, and no inferred receptors were enabled.

#### Live test of causal oral motor timing

In the three-second near-food development trace for seed 24405, changing
the oral and neck commands to take effect in the next 20 ms coupling
window reduced boundary-certified wet samples from four to zero. A
foot still touched sugar in all 150 samples. The first observed body
separation occurred in the 0.04 s input window, when the earlier trace applied a 0.090 rad
neck command that the causal trace had yet to apply. Odor and wind
samples first differed at 0.06 s. The first recorded neural-count
difference was at 0.42 s and the first applied leg-drive difference
at 0.90 s. The causal trace had zero labellar sweet-afferent spikes,
zero fill or empty motor spikes and zero verified bouts. Its minimum
logged labellar height was 0.195 mm, versus 0.048 mm in the earlier
trace. The independent transport audit reproduced zero intake and
zero swallowed volume in both arms.

From 1.96 s until 2.04 s, both forefeet were still on sugar in both
traces and the earlier controller began a larger extension-motor
burst. At 2.04 s the causal fly lost left forefoot contact and kept
right contact, while the earlier fly retained both. In crossed body
replays, the causal oral command sequence produced zero wet windows
with the earlier walking sequence. The earlier oral sequence, delayed
one window and applied with the causal walking sequence, produced nine
windows wet at both ends. The two unchanged command sequences exactly
reproduced their archived body and mouth geometry. This isolates weaker
oral recruitment as the immediate limitation in this seed. The crossed
replays are fixed-input mechanical probes.

An isolated replay of exact incoming events reproduced the MN9 and
MN4a spikes and sampled states in both archives. Before the earlier
fly's first taste, there were 33/36 spikes in the earlier trace versus
9/8 in the causal trace. Replacing only the older excitatory spike
trains in the causal replay produced 32/53, while replacing only older
inhibitory trains produced 7/8. Among the single-group corrections,
DNge080 had the largest effect at 22/39. Replacing DNge080, DNge062,
DNge059, GNG108 and GNG120 together gave 31/53. These fixed-input
diagnostics point to reduced premotor excitation before taste. They
do not specify a rate boost or any change to the live controller.

The articulated-mouth confirmation audit now independently replays
credited contacts at the body physics cadence. It fails a result if
the labellum leaves the sugar within an otherwise wet twenty-millisecond
window, or if a window relied on uninterrupted liquid inlet contact for
filling but the inlet is interrupted. The audit requires the replay to
match the recorded body and mouth geometry. On the earlier development
trace it independently matched 125 body windows and confirmed all four
reported wet windows at 0.1 ms. This was still short of a verified bout.

An observation-only run of development seed 24405 reproduced all 150
body, neural and oral probe samples of the causal trial. It finished
with zero wet contact and zero meals. The expanded recording allowed
an exact replay of the seven sampled upstream groups and the two
extension motor groups with their recurrent connections intact. The
replay matched all observed spikes and its maximum voltage error was
2.1e−13 mV. In this larger circuit, substituting earlier recordings
of shared excitatory parents brought the first DNge080 spike from
2.050 to 1.992 s. Substituting only shared inhibitory parents brought
it to 1.725 s. By 2.34 s the two extension motor groups fired 9/8
times in the unchanged replay, 30/42 with the excitatory substitution,
and 37/41 with the inhibitory substitution. Shared parent coverage
accounted for at least 96% of external incoming weight for each
group except ANXXX255, where it covered 72%. Upstream inhibition can
therefore affect extension recruitment despite the weak effect of
changing inhibition directly at the motor cells. These replays use
fixed parent signals and do not establish which physical sensor
input caused the original difference.

The production neural solver now caches the first tick when each
neuron can receive input after a spike. The prior solver and this
version matched all checkpoint arrays and 6,090 spikes over 200
paired calls, including forced input, gap junctions and synaptic
depression. On a synthetic 60,000-cell, 2.8-million-edge graph, four
alternating comparisons reduced median CPU time from 1.352 to
1.141 seconds with the same 17,197 spikes. That timing measures the
neural kernel and does not estimate full trial speed.

The second emitter was tested independently in 24 fresh development
layouts, with a stationary concentration probe at the first serving's
center. The original puff field was continuous at the emitter switch.
Concentration from the new source exceeded both residual old odor and
0.01 simulator units for three successive samples in all 24 layouts.
The first qualifying interval began 0.12–0.64 s after the switch, with
a median of 0.18 s. Original puffs could persist elsewhere for 0.94–0.98 s.
This measures the physical availability of odor from the second serving
and leaves navigation after feeding untested.

In the two 24405 traces, the seeded plume and archived antenna poses
reproduced the recorded odor concentrations within 9e−16 units. The
geometry can be partitioned into planar thorax movement, thorax yaw,
and antenna displacement relative to that yaw frame. Each contribution
was averaged across the six possible orders of substituting those
components. From 0.34 to 0.96 s, the relative antenna movement accounted
for 93.5% of the summed absolute concentration changes. From 0.96 to
1.96 s, its share fell to 4.0% as thorax translation and yaw dominated.
The relative component includes head motion and thorax roll and pitch.
Both complete precontact input replays reproduced the original sampled
spikes and voltages through 2.34 s. The odor and wind substitutions are
separate circuit tests and do not determine live feeding performance.

All five fixed-input whole-CNS runs finished. By 2.34 s the causal
reference produced 9 MN9 and 8 MN4a spikes. Substituting the earlier
odor alone produced 2 and 0, the earlier wind alone 6 and 1, and
the earlier tarsal inputs alone 9 and 8. The earlier unmodified
reference produced 33 and 36. Its stronger burst began before the
tarsal inputs differed, and oral sensory inputs were zero in both
traces throughout this interval. The joint odor and wind history
explains the early difference in this matched replay.

Crossing just the two physical neck-joint angles in the verified
archived poses attributed 94.1% of absolute concentration changes
from 0.34 to 0.96 s directly to the neck. Odor already samples the
moving antennae. The existing wind encoder instead projects from
thorax heading, including when the brain pitches the head. An
opt-in development setting, `native_head_frame_wind`, transforms
incoming airflow to the current simulated head plane before the
same zone C/E projection. The existing rates and antennal axis are
used with the projected magnitude. This geometry follows the
measured effect of wind acting on the arista and assumes negligible
response to airflow normal to the head plane. That last assumption
has no walking-fly calibration here.
[Antennal displacement study](https://doi.org/10.1016/j.neuron.2019.03.012)

Recomputing both wind encoders on the same 150 verified physical
poses changed the zone stimulus by 0.64 Hz on average and 2.63 Hz
at most, with no zone changing between active and silent in this
trial. A separate estimate from consecutive antenna positions gave
a 90th-percentile apparent wind-bearing change of 0.17° from antenna
translation during 0.34–0.96 s. It rose to 2.66° from 0.96–1.96 s.
These values describe the recorded motion and airflow model. They
do not calibrate receptor responses to antenna motion.

The matched three-second live wind trials completed under one source
hash with only `native_head_frame_wind` differing. The original arm
reproduced all 150 archived samples. The head-plane arm reduced MN9/MN4a
from 9/8 to 2/0 spikes and raised the minimum tip height from 0.195 to
0.402 mm. Both arms retained at least one foot on sugar throughout.
Both had zero sustained oral contact, zero pump spikes and zero verified
meals. The head-plane option remains a development perturbation.

A second matched three-second comparison started 66.6° off the food
bearing on development seed 24411. Both runs used the current causal
motor timing and identical inputs other than `native_head_frame_wind`.
The thorax-frame reference recorded zero DNg97/DNg100 spikes. The
head-plane run recorded three DNg97 and four DNg100 spikes, producing
28 nonzero forward-command windows. Closest antenna approach changed
from 10.109 to 10.055 mm and net yaw from 14.26° to 10.33°. Neither fly
made foot contact or ate. The archived run used for the initial layout
had earlier oral actuator timing. The earlier timing changed physical
pose at 0.04 s and recorded spikes at 0.46 s, so the archive is outside
this matched comparison. The current result gives no reason to change
the default wind encoder.

A static search at the verified physical poses varied existing oral
joint angles while preserving the rest of the body. Candidate poses
had to satisfy the actual wet lobe and open inlet tests without crossing
the floor. Changing only the pooled extension yielded witnesses at 2
of 150 causal reference poses. Allowing both lobes to open gave 115,
and also allowing pitch in the 0–15° command range gave 143. At the
original neck angles one lobe alone gave 111 left-side and 112 right-side
witnesses. In the head-plane trial, either lobe alone gave 129 witnesses.
The lowest tested extension needed for a unilateral witness was 0.725
in the original arm and 0.700 in the head-plane arm. The largest live
requests were 0.694 and 0.148, respectively. Each static witness may
use a different joint position. The search gives no contact duration,
pump activity or verified meal credit.

The RIKEN source trajectories contain 75 sucrose trials. At a sustained
100° haustellum threshold, 31 trials from 15 tethered females met the
analysis criteria. Median 10–90% rises across per-fly medians were 0.195
and 0.248 s in the 0.25% and 1% sucrose groups. Quartile ranges were
0.091–0.297 and 0.223–0.370 s, respectively. Sampling was every 50 ms.
The current pooled command needs about 0.330 s for that rise under a
saturating target, before any additional body response. The recorded
joint angles bound the time scale and do not identify muscle constants
or motor spike rates in walking males.
[Published trajectory dataset](https://doi.org/10.60178/cbs.20250801-001)

A body replay then reduced the pooled rise constant from 0.15 to
0.10 s using the same recorded motor spikes and the same causal
command timing. The unmodified replay reproduced all 150 positions,
labellar surfaces and inlet records. Faster rise increased the peak
extension request from 0.694 to 0.816 and lowered the closest tip
height from 0.195 to 0.153 mm. Both variants had zero wet windows.
Against the original fixed-pose reach scan, the faster command
reduced the smallest gap to a sampled feasible extension from 0.143
to 0.044 but never reached it at the required time. The rate change
alone remains insufficient in this development replay.

#### Causal oral actuation at the neural tick

The baseline applies mouth and neck commands at the next 20 ms
coupling boundary. A diagnostic replay instead used the actual
0.1 ms spike timestamps. It retained the 20 ms rate window and
the same activation constants, updating both causally at each
physics step after the corresponding neural tick. Leg commands
and the world were fixed. The original replay reproduced all
150 body and mouth poses, odor samples and foot-contact labels.

The timestamped mouth-only arm used 17 extension and 40 left
abduction spikes. Its minimum tip height was 0.1984 mm, compared
with 0.1955 mm in the reference. Including the 81 exactly recorded
neck spikes gave 0.1983 mm. Neither variant touched liquid at a
sample boundary. Adding neck timing changed antenna concentration
by a mean absolute 0.00239 plume units, with a maximum of 0.01981
at 2.04 s and one changed foot-contact sample. In the earlier
0.34–0.96 s interval the mean difference was 0.000134 plume units.
This body-only result measures reach and changed sensory input
under the recorded commands. The effect of that input on live
brain recruitment requires a closed-loop comparison.

The matched live timestamped development trial finished all 150
windows. Compared with the reference, the first body and odor
differences appeared at 0.04 and 0.06 s. The first difference in
recorded spikes occurred at 1.56 s, and the first applied leg
command differed at 1.74 s. MN9/MN4a dropped from 9/8 to 1/0
spikes, and the closest sampled mouth height rose from 0.195 to
0.418 mm. Both flies kept a foot on sugar throughout. Both had
zero mouth contact, zero pump spikes and zero verified meals.

The standard scorer rejected the alternative actuator timing
after the trace and physical run manifest were written. Its
audit expects the existing next-window commands. An independent
physics replay reconstructed all 150 poses, labellar surfaces,
inlets and odor inputs from the recorded spikes and leg commands.
It verified a peak extension command of 0.074, a minimum tip
height of 0.4181 mm and no sampled contact. The default timing
and registered benchmark stay in use.

#### Tarsal taste relay recruitment

The published Figure 7A groups a cholinergic premotor relay as
Sink and Synch. Calibrating its drawn output widths against the
figure legend estimates 173, 57 and 90 contacts to Roundup, MN9
and Foxglove. GNG159 in the pinned atlas has 184, 60 and 93 such
contacts and receives contacts from both AN01B004 and Bract II.
It is the closest anatomical match among the tested types. The
earlier DNg61 intervention covered the original Sink candidate,
which lacks the two reported inputs in the pinned atlas. The
figure supports GNG159 as a candidate without supplying body IDs.
[Published taste circuit](https://doi.org/10.1016/j.cell.2026.08.016)

Both archived near-food trials had silent Bract I, Bract II and
GNG159 through the first 2.34 s, despite 198 and 235 AN01B004
spikes. A new observation-only capture reproduced all 150
original body and neural samples. Its exact recurrent slice
reproduced spike times and state to within 1.71 × 10⁻¹³ model
units. Causal reference counts over 3 s were 206 for AN01B004,
263 for AN05B106, zero for both Bract groups and GNG159, and six
for Roundup.

With the input outside this recorded slice held fixed, removing
GNG093 inhibition onto the Bract and premotor candidates gave
two GNG159 spikes. MN9/MN4a changed from 9/8 to 9/10. Removing
all inhibition onto those intermediate cells gave 66 GNG159 and
57 Roundup spikes, while MN9/MN4a reached only 15/11. Removing
inhibition at the extension motors alone gave 13/52. Removing it
at both the intermediate and motor layers gave 38/77. The result
shows inhibition acting at several stages in the simulated circuit
and provides no physiological basis for deleting those pathways.
No disconnection was used in the live fly or in the benchmark.

#### Short-term weakening of selected inhibitory pathways

An exact recurrent replay of the causal seed 24405 diagnostic
reproduced all 150 recorded windows and their spike times, with
maximum sampled state error of 1.71 × 10⁻¹³ mV. The test modified
36 inhibitory edges with recorded arrivals. These edges ran from
GNG093 to the Bract and candidate premotor cells and from GNG130
and GNG180 to MN9 and MN4a. Each source's first spike retained full
efficacy, subsequent spikes depleted a resource by 10% or 25%, and
the resource recovered exponentially over 0.10 or 0.50 s. The
largest perturbation was also tested separately at each layer.
For comparison, each edge received the same total inhibitory
impulse under a constant attenuation. Zero depletion reproduced
the baseline spike and sampled state arrays exactly.

At the strongest setting, the recorded inhibitory impulses fell
to 15%, 13% and 30% of baseline for the three source types. The
dynamic replay gave 12 and 5 Bract I and II spikes, up from zero,
while the matched constant reduction gave 14 and 3. GNG159 stayed
silent in every condition. MN9 and MN4a remained at 9 and 8 spikes
in every dynamic condition. The largest constant reduction gave
10 and 8. Short-term weakening along these pathways was insufficient
to recover extension-motor activity in this trace. The resource
parameters were sensitivity probes without direct calibration for
these synapses. No parameters were changed in the live controller,
and the replay measured no physical feeding outcome.

#### Foreleg hair-plate input to the extension pathway

Two physical replays matched all 150 body and mouth-geometry
samples in each seed 24405 recording. In the critical 1.96–2.34 s
interval before oral taste, the six simulated foreleg coxa joint
coordinates spanned 0.25–2.48° in the earlier recording and
3.24–10.04° in the causal recording, which had weaker extension
recruitment. The recorded joint coordinates have no calibrated
conversion to the anatomical angles and calcium activity measured
in the CxHP8 preparation. [Published CxHP8 recordings](https://doi.org/10.5061/dryad.fxpnvx153)

A new 3 s observation-only capture reproduced all 150 original
samples. All 12 candidate SNpp45 foreleg hair-plate cells were
silent. Four left-side candidates contributed six anatomical
contacts to the same AN10B009 cell, body 22499. The exact
recurrent slice matched observed spikes and sampled state to
within 7.11 × 10⁻¹⁴ mV. Staggered 20, 60 and 120 Hz spike trains
in the four receptors, and a synchronous 120 Hz comparison, gave
identical spike times across the captured recurrent slice. Even
the synchronous pulse changed the relay's sampled voltage by at
most 0.96 mV.

An isolated positive control supplied a fixed pulse to body
22499 itself. At 60 Hz, GNG120 rose from 5 to 33 spikes, while
MN9 and MN4a stayed at 9 and 8. At 120 Hz, GNG120 rose to 101
and the motor counts to 17 and 26. These controls show capacity
downstream of the relay as well as a failure to recruit it through
the selected hair-plate route. The pulse rates probe sensitivity
and provide no calibrated model of natural firing. They were used
only in the recorded neural slice. This development observation
had zero mouth contact and zero verified meals.

The same slice was tested with foreleg tactile bristle types from
BANC's cross-dataset annotations. Of 116 published rows, 109 matched
the pinned atlas by body ID, type and side. Within this slice, ten
right-side SNta45 cells provided 23 contacts to AN01B004. A recorded
SNta29 contact led to AN13B002, outside the recurrent slice used for
this comparison. The 20, 60 and 120 Hz staggered pulse tests of the
included tactile input left the eight groups' spike totals unchanged,
including 206 AN01B004 and 9/8 MN9/MN4a spikes. The result applies
to the recorded direct route into this slice. It leaves pathways
through other central relays unresolved. [BANC annotation dataset](https://doi.org/10.7910/DVN/7WTH1N)

#### Joint-specific mouth commands constrained by measured angles

Published mean bars give approximately 86° of rostrum protraction
and 23° of haustellum extension during MN9 activation from rest.
MN4 activation from rest moved the haustellum by approximately 17°.
Natural feeding in the matched tethered control moved the haustellum by
about 100°. With MN4 or MN9 individually silenced, feeding produced
about 8° or −1° of haustellum movement, respectively. These are
different experimental conditions, with normalized changes from
each animal's own starting pose. They constrain the endpoint
effects and leave the rate-to-angle curve and the interaction
between simultaneous motor inputs unidentified.
[McKellar et al., Figures 7 and 8](https://doi.org/10.7554/eLife.54978)

We replayed both causal seed 24405 wind recordings using those
isolated and silencing effects as alternative endpoint ratios.
MN9 and MN4a commands updated from the preceding 20 ms of recorded
spikes and retained the activation filters. The experimental arms used independent filters with
either the stock saturation rate per group or the same stock rate
per recorded motor cell. Haustellum coupling used the product or
overlap of the two activation levels, mapped to the existing joint
travel. Head, legs and labellar abduction kept their recorded
inputs. The mouth model has no separate MN6 elongation actuator.

The stock replay exactly matched all 150 body and geometry windows
per recording. Each arm tested actual labellar surface and joint
inlet contact at every 0.1 ms physics step. In the causal reference
the best sampled tip height changed from 0.195 to 0.184 mm. In the
head-plane recording the best change was from 0.402 to 0.398 mm.
Both stock arms and all eight experimental replays had zero
physical oral contacts. Independently decoding these two groups
under the tested mappings was insufficient. The registered
controller and confirmation trials did not use these commands.

A static geometry check then sampled the two joint angles across
the existing travel in 5% increments, with the recorded body, head
and lobe poses fixed. For both the pooled and independent joint
grids, 137 of 150 poses admitted exterior surface contact without
floor penetration. Only two admitted both surface and inlet
contact. The recorded aperture exceeded the development model's
5 µm opening threshold in four sampled end-of-window poses. At
the two inlet-reachable poses, 1.72 and 1.76 s, the pooled sweep
needed 90% and 95% extension. Applied live extension was 6.6%
and 5.9%; it peaked at 69.4% about half a second later, when the
mouth had no inlet-reachable pose on the tested grid.

An additional exact replay sampled the aperture every 0.1 ms.
It exceeded the opening threshold in eight intervals, the longest
20.2 ms, with a peak gap of 9.10 µm. No interval touched liquid.
The left MN7 pair emitted 40 spikes and the right pair emitted
zero. These observations separate two timing requirements. The
mouth needs enough extension for exterior contact and an open
inlet that reaches liquid during a live pump stroke. Sharing the
same leg, head and lobe outputs left both requirements unmet in
the body tests. The static witnesses supply no duration or feeding
credit.

#### Premotor inputs to the labellar opener

An exact replay of MN7, MN8 and the extension motors reproduced
the causal seed 24405 motor spikes. A new observation-only run
recorded the upstream circuit and matched the 150 original body,
neural and oral probe samples. That run again recorded zero physical
mouth contact and no ingestion.

During 1.96–2.34 s, the left MN7 pair emitted three spikes and
the right pair emitted zero. Removing the direct GNG164 and GNG298
inputs in the recorded slice raised the left count to eight. Removing
all direct inhibition raised it to 12. Both right-side cells stayed
silent. Removing the GNG472 pathway into MN7 eliminated all 40 left
spikes over the three seconds. Exchanging the left and right GNG472
spike trains left the right MN7 cells silent. Using the female
FlyWire side proportions while preserving the total male weight of
those connections yielded four left spikes and zero right spikes.
These comparisons identify an excitatory recruitment deficit on the
right under the tested model and recorded inputs.
[MaleCNS GNG472](https://reiserlab.github.io/celltype-explorer-drosophila-male-cns/types/GNG472.html)
· [Female FlyWire v783](https://zenodo.org/records/10676866)

Sternum (GNG585) makes 244 contacts onto GNG472 in the pinned
graph, matching the published pathway. In the causal recording,
removing those contacts and its direct MN7 contacts left 40 left
MN7 spikes, with a one-spike redistribution between the two cells.
GNG557 supplied most of the recorded GNG472 excitation. Removing
its input in the recurrent slice silenced GNG472 and both labellar
motor groups, while both extension groups kept their recorded
counts. Removing just the 97 recurrent contacts between the GNG472
cells reduced their combined spike count from 300 to 230 and MN7
from 40 to three. This identifies the pathway supplying the dry
trace's opening activity. No recorded neuron was disabled in the
live controller.
[Published taste pathway, Figure 6J](https://doi.org/10.1016/j.cell.2026.08.016)
· [MaleCNS GNG557](https://reiserlab.github.io/celltype-explorer-drosophila-male-cns/types/GNG557.html)

Separate replays substituted naturally recorded oral receptor events
from the earlier 24405 trial over 2.34–3.00 s, including its four
wet windows. All recorded incoming weights from the substituted cell
types were covered in the selected slice. The 187 bristle events
raised left MN7 from 11 to 19 spikes. The 434 sweet-afferent events
recruited 32 GNG042 spikes, while GNG015 and right MN7 remained
silent. Adding both receptor streams and the five recorded Sternum
spikes yielded 20 left MN7 spikes and zero right MN7 spikes. The
selected circuit's maximum exact sampled state error was
7.11 × 10⁻¹⁴ mV. The result isolates the response to actual wet-trace
inputs in a slice with other activity fixed. It measured no new
physical contact or ingestion.

The two MN6 labellar extensor cells were also silent throughout
both causal wind traces. The earlier recorded body emitted eight
MN6 spikes, all before its first wet window, during 1.96–2.34 s.
This gives a specific additional recruitment discrepancy at the
mouth. The current geometry has lobe spreading actuators. It has no
independent sagittal labellar actuator for MN6.

#### MN6 recruitment and labellar pitch

The published anatomical drawing shows MN6-driven labellar
extension as a sagittal rotation at the distal labellar joint.
In the published activation example, a visible labellar feature
moved approximately 9–10 pixels forward and four pixels down
relative to a stationary eye in the camera projection. Most of the
observed movement had occurred by 0.12 s after stimulus onset.
This single movie provides neither a reliable three-dimensional
joint angle nor a motor-rate transfer curve. [McKellar et al., Figure 9 and Video 19](https://doi.org/10.7554/eLife.54978)

A fixed-pose geometry assay reconstructed the recorded labellar
surfaces and inlet sites for all 150 windows in each of the older
and causal body traces. It then added sagittal rotation at the lobe
roots without changing the recorded leg, head, mouth extensor or
abduction commands. The causal trace had zero exterior contact
even when both lobes were allowed to rotate synchronously through
the −45° to +45° sensitivity grid. In the older trace the grid
increased exterior-contact witnesses from eight to eleven and
gave zero inlet witnesses. Driving pitch from the earlier MN6
spikes with the stock per-cell rate and activation assumption gave
seven or eight exterior witnesses depending on the rotation sign,
with zero inlet witnesses. These poses cannot establish continuous
contact or ingestion.

Separate observation-only runs with the archived source for each
trial reproduced all 150 original body, neural and oral-probe
windows. Both trials finished with zero verified servings. The exact
two-cell MN6 replays matched both recordings with sampled state
error at most 1.42 × 10⁻¹⁴ mV. Before 2.34 s, the causal replay
produced zero MN6 spikes and the earlier replay produced three and
five in the two cells. Substituting the earlier recorded excitatory
inputs into the causal slice produced four and five spikes. Swapping
the inhibitory inputs alone produced one and zero. Substituting just
the excitation from DNge080, GNG226 and GNG108 recovered three and
five. Among those groups, GNG226 alone produced one and two, and
the other two individually produced none.

The shared-parent contact audit places GNG108 as the largest measured
excitatory input to GNG226 during 1.96–2.34 s. Contact counts weighted
by observed spikes were 1,675 and 1,871 for the two cells in the
earlier recording and 257 and 175 in the causal recording. This audit
uses published anatomical contacts and observed activity. It leaves
GNG226 membrane dynamics unmeasured.

Exact Roundup (GNG108) replays for the same recordings matched the
sampled states within 1.42 × 10⁻¹⁴ mV. Roundup fired six spikes in
the causal replay before 2.34 s and 33 in the earlier replay.
Transferring earlier external excitation produced 37 spikes and
transferring inhibition produced nine. Transferring DNge059
excitation alone produced 23. DNge059, GNG169 and DNge042 together
produced 26. The earlier activity from the monitored tarsal relay
groups alone preserved six spikes. The replay identifies upstream
excitation contributing to the silent extensor response in this
seed. The live controller, scoring and held-out trials were untouched.
[MaleCNS GNG226](https://reiserlab.github.io/celltype-explorer-drosophila-male-cns/types/GNG226.html)

#### Brain-driven backward walking in the wide-heading development trial

The current body has a reverse stride for turning, while its native
speed readout binds forward commands from DNg97 and DNg100. In the
archived wide-heading trial, the four moonwalker descending neurons
(MDNs) had a mean rate above 20 Hz in 62 of 150 windows, computed from
the preceding 250 ms of recorded spikes. The first qualifying window
was at 0.28 s and the peak was 62 Hz. Published patch-clamp recordings
associate higher MDN rates with backward walking and show tonic
activity at rest. [Liessem et al., Figure 5](https://doi.org/10.1016/j.cub.2026.06.045)

The bounded public-data extract contained three complete FlyID
segments of 221, 117 and 271 seconds. With 250 ms bins and the 3 mV
spike-prominence cutoff, the three stationary median rates were 8,
16 and zero Hz. The median rates during retreat faster than 0.5 mm/s
were 44, 20 and 20 Hz. The cutoff sensitivity checks used 2–4 mV
with a 5 ms minimum spike interval. We used the first recording's
stationary 90th-percentile rate of 20 Hz and a fitted linear slope of
0.01217 mm/s per Hz above it, capped at 1.279 mm/s. On the other two
complete recordings, the fixed mapping's correlation with signed
speed was 0.40 and 0.23, and its RMSE improved by 0.026 and 0.007 mm/s
over zero speed. This small observational check supports the direction
of the mapping and shows substantial rate variability across flies.
[Public recording and analysis code](https://doi.org/10.6084/m9.figshare.29625239.v1)

In a separate food-free body test, equal bilateral reverse drives
of −0.05, −0.10 and −0.15 produced average reverse speeds of 0.062,
0.778 and 1.656 mm/s over the last 0.6 seconds. Mirroring the leg
commands at a mean drive of −0.20 produced about −20.4° and +19.8°
rotation over the same interval, with reverse translation in both
cases. The experimental readout used the measured speed curve to
convert the recent MDN spike rate into an opposing stride request.
It retained the existing forward and yaw readouts. The new actuator
received only its past spike counts and the calibration. It received
no sensory labels, food location, or search state.

The archived descending census covered 14–18% of each MDN's signed
excitatory anatomical contacts and 7–9% of its inhibitory contacts.
DNpe023 accounted for the largest observed excitatory contacts
weighted by spikes. Its total during 0.28–1.50 s was 51,696 in the
thorax-frame wind recording and 35,796 in the head-plane recording.
The stronger late head-plane MDN activity coincided with the larger
late DNpe023 total. These counts identify a candidate input for an
exact replay. The much larger unobserved parent population prevents
attributing the recorded MDN activity from these counts alone.
[MaleCNS DNpe023 annotation](https://reiserlab.github.io/celltype-explorer-drosophila-male-cns/types/DNpe023.html)

The live three-second diagnostic used development seed 24411 with
the same archived stock source and input settings. The first 14
recorded physical and neural windows matched the stock reference
exactly after excluding two recorder-only fields. All 150 forward,
backward and yaw commands independently reconstructed from spike
counts, including their application in the following physics window.
The first reverse command appeared at 0.28 s. Twenty decisions had
a backward component. The change also recruited three forward-readout
spikes, while the stock trace had zero. Filtering extended those
three spikes into 116 windows with a positive command over 0.00001.
The applied common drive peaked at 0.057, with 12 windows at or above
0.05. The existing food-free body calibration measured 0.037 mm/s of
forward motion at a bilateral drive of 0.05.

Closest antenna distance increased from 10.109 to 10.476 mm. Net
yaw fell from 14.38° to 0.60° and signed forward displacement was
−0.119 mm in the stock run and −0.024 mm in the experimental run.
Both trials finished with zero foot contact, oral contact, and verified
servings. Binding this single reverse command altered the closed-loop
behavior and did not improve approach in this layout. The experimental
binding remains outside the native controller and frozen benchmark.

#### Identifying and testing leg position feedback

The 30-second stock development recording contains 12 spikes across
the four DNb08 neurons. DNb08 was silent in the current three-second
wide-heading stock trial, even while the leg rhythm interneurons
were active. Published activation experiments show that DNb08 can
recruit rhythmic leg movements with a different motor output from
DNg100. The sparse DNb08 spikes in this recording provide little
additional evidence for sustained forward drive.
[Experimental leg rhythm circuit, Figure 5](https://doi.org/10.1038/s41586-026-11195-y)

MaleCNS v1.0 identifies SNpp50 and SNpp51 as proprioceptors, and
the earlier shared annotation identifies both as position-sensitive
claw cells. Their direct motor targets separate the two groups.
Across the middle and hind legs, SNpp50 supplied 292 direct
contacts to verified tibia extensors, 11 to main flexors, and 39
to accessory flexors. SNpp51 supplied four contacts to extensors,
258 to main flexors, and 22 to accessory flexors. Restricting the
receptors to matching body IDs, types, and sides in the published
BANC supplement preserved those preferences. Prior experiments in
female forelegs found that flexion-sensitive claw cells excite
extensors and extension-sensitive claw cells excite flexors. The
matching antagonist wiring supports assigning SNpp50 to flexion and
SNpp51 to extension for the tested middle and hind leg populations.
[Published antagonist wiring](https://doi.org/10.1038/s41467-025-59302-3) ·
[Published BANC annotations](https://doi.org/10.7910/DVN/7WTH1N)

Body-only replays reproduced all 150 saved body poses and yaw values
in each of the thorax-frame, head-plane and reverse-motor recordings
of seed 24411. Across the 450 recorded windows, all middle and hind
knees stayed below 90°. In the stock recording the two middle knees
stayed around 57–64° and the hind knees around 64–74°. A linear
angle encoder with 90° as the transition and a 60 Hz full-range
sensitivity assumption would drive flexion afferents in all four
legs throughout that stock recording. Estimated peak rates were
21–22 Hz in the middle legs and about 17 Hz in the hind legs.
These are modeled sensory input rates. Published imaging supports
the static-angle dependence and exhibits individual angle tuning and
hysteresis. It does not establish the absolute spike rates used here.
[Published leg-position imaging](https://doi.org/10.1016/j.neuron.2018.09.009) ·
[Measured tuning differences within a group](https://doi.org/10.1016/j.neuron.2023.07.009)

In a food-free body calibration, bilateral commands of 0, 0.05, 0.125,
and 0.43 yielded mean forward speeds of 0.004, 0.037, 1.111, and
6.063 mm/s, respectively. All four measured knees stayed below 90° in
all sampled windows. At 0.43 the middle knees peaked near 65.3° and
the hind knees near 86.6°. A separate forward-kinematic scan of the
shipped one-step template found a 110.1° hind-knee peak at unit
amplitude, with 32.7% of the phase above 90°. At amplitude 0.43 that
peak was 84.8°. The two measurements bound the angles available to the
encoder at those commands. They supply no basis for increasing gain or
changing the posture of the fly.
[NeuroMechFly v2 body and locomotion model](https://doi.org/10.1038/s41592-024-02497-y)

The matched three-second live development test added 88 middle and
hind leg claw inputs from the current body joint geometry. The
experimental input received no target data. It preserved the native
motor bindings, starting pose, and mouth-contact and transport checks.
An independent physics replay verified all 150 poses and the preceding
sensor geometry. The modeled flexion group fired 3,036 spikes and the
extension group fired zero. Compared with stock, halting DNge129
activity fell from 331 to 205 spikes and backward-walking MDN activity
fell from 240 to 10. DNg97, DNg100, and DNb08 were silent in both
arms and positive common drive stayed at zero. The fly pivoted 23.49°
versus 14.38°, and the closest antenna distances were 9.949 and
10.109 mm. Both arms had zero foot contacts, oral contacts, and
verified meals. This feedback changed locomotor activity without
restoring forward walking in the wide-start trial.

Among direct parents recorded in both arms, the summed contact-count
times spike-count contribution fell on both sides of the walking
balance. For DNg100 it fell from 343,640 to 205,957 for inhibitory
parents and from 23,411 to 5,171 for excitatory parents. For DNg97 it
fell from 97,165 to 24,554 and from 11,064 to 3,939, respectively.
These totals cover 13.8–26.7% of signed anatomical contacts across
the two walking types and do not reconstruct synaptic current. In
the measured excitatory subset, DNge042 supplied the largest drop
to DNg100 and DNpe023 supplied the largest drop to DNg97. This gives
specific inputs to capture while testing why reducing the halting
signal failed to recruit forward output.

The same physical feedback was evaluated on a three-second near-food
development layout, seed 24405. The fly had at least one foot on
the serving in all 150 windows of both runs. In the feedback arm,
MN9 dropped from nine to four spikes and MN4a from eight to zero.
MN7 activity was 40 spikes in the reference and 38 with feedback.
The minimum recorded labellar tip height rose from 0.195 to 0.396 mm.
Both runs recorded zero wet mouth or inlet windows. Independent
reconstruction of the native feeding motor output and transport
confirmed zero aspirated liquid, zero swallowed liquid and zero
verified meals. The experimental joint feedback did not improve
feeding in this layout and remains outside the native controller.

#### Exact arrivals at the forward walking cells

An observation-only repeat of the same wide-start stock layout
reproduced the first 75 archived windows, including body position and
yaw, odor, motor commands and the original recorded spike counts.
The incoming spike monitor covered 3,855 presynaptic cells and 7,472
edges into ten recorded cells. Reconstructing all recorded spike
times and sampled states from those inputs gave a maximum state error
of 9.19 × 10⁻¹² mV. The highest sampled voltages of DNg97 and DNg100
were −51.23 and −54.36 mV.

Removing the three largest active inhibitory source types per walking
group jointly in the fixed-input replay raised those peaks only to
−51.11 and −54.27 mV. Both types stayed silent. With all direct
inhibition withheld, DNg97 and DNg100 fired 99 and 15 spikes, respectively.
The intact experiment produced zero walking spikes. This identifies a
distributed constraint in the model. The global omission is a
diagnostic of sensitivity and supplies no live mechanism for releasing
inhibition during foraging.

The feedback-arm capture exactly matched its own archived 75 windows,
including the measured claw inputs. Its replay error was 1.14 × 10⁻¹³ mV.
The two walking groups again produced zero spikes with their recorded
inputs. The complete matched arrivals refine the earlier partial census.
Across the first 1.5 seconds, summed excitatory impulse fell from
7,347 to 4,243 model units into DNg97, and increased from 2,862 to
3,255 into DNg100. The respective inhibitory totals fell from 62,919
to 34,849 and from 138,929 to 76,572. These sums describe impulse
magnitude before membrane integration. Both groups had lower peak
sampled voltages in the feedback condition.

In the feedback replay, transplanting the stock excitatory arrivals
produced one spike in DNg97 and zero in DNg100. Substituting the stock
inhibitory arrivals or the individual DNge042, DNpe023, or DNge129
trains produced zero spikes in both groups. Under complete direct
inhibition omission, the feedback trace yielded 45 DNg97 and 18
DNg100 spikes, compared with 99 and 15 for stock. The two groups
responded differently to the feedback. Restoring a single observed
presynaptic train was insufficient in both groups.

In the same three-second recordings, DNg75, DNg55 and DNg16 fired
8, 3 and 38 spikes with stock input and 2, 0 and 9 with leg feedback.
The longer development recordings did not include all cells of those
types. A 2026 preprint reports that stimulating any of the three
types alone failed to initiate walking in decapitated flies. DNg75
coactivation with DNg100 improved stepping frequency and tripod
coordination. Pairing DNg100 with DNg97 produced the largest speed gain.
These results support checking joint recruitment when walking resumes.
[Optogenetic coactivation experiments, Figure 4](https://doi.org/10.64898/2026.04.29.721658)

#### Timing checks and an identified sensory configuration bug

Exact-input replays shifted the entire excitatory stream by −40 to
+40 ms and separately dispersed presynaptic phase by ±5 ms across 12
draws. Every timing variant preserved each target's excitatory
impulse. Reported spike counts exclude the first and last 40 ms. The
wide-start stock layout produced at most one DNg97 spike under any
variant and never a DNg100 spike. Both groups stayed silent in the
leg-feedback layout. The 0.8-second temporal-vision development
recording of seed 24412 provided a positive timing check. Its one
DNg97 spike and two DNg100 spikes ranged from zero to six and zero to
seven, respectively, under the pooled shifts. The effect of these
timing changes depended on the recorded circuit state.

Separate decay constants were tested with peak-matched and
charge-matched events. The 1.7 and 2.8 ms excitatory anchors come from
cultured pupal neurons and adult Kenyon-cell input, respectively. The
2.67, 5.4, and 9.3 ms inhibitory examples come from pupal and embryonic
cell cultures. These recording types delimit a sensitivity screen.
The walking and oral motor neurons' own constants remain unmeasured.
No wide-start arm produced more than one walking spike under any
variant. In the dry near-food replay, both tested pump groups remained
silent, and charge-matched variants reached at most 14 MN9 and 15 MN4a
spikes from the nine and eight stock spikes. This screen supplies no
working change to walking or ingestion.
[Adult excitatory recordings](https://doi.org/10.1152/jn.01283.2007) ·
[Pupal synaptic currents](https://doi.org/10.1523/JNEUROSCI.23-27-09246.2003) ·
[Embryonic inhibitory recordings](https://doi.org/10.1523/JNEUROSCI.23-11-04625.2003)

Kim et al. identified PD2a1/b1 and PV5a1 as sustained and transient
outputs of the same DM1 projection neurons, with different roles in
upwind walking. Reanalysis of the public paired recordings reproduced
recovery constants of 0.672 and 1.791 s, respectively, and facilitation
decay of 84.6 ms for PV5a1. The population amplitude fits had R² of
0.906 and 0.800 across four and six recorded pairs. The pinned MaleCNS
atlas provides direct DM1 input to all three named types. Their routes
to the selected forward-walking neurons extend beyond the immediate
descending layer in this atlas.
[Paired recordings and walking perturbations](https://doi.org/10.1016/j.cub.2025.05.051) ·
[Source data](https://doi.org/10.5281/zenodo.15625190)

The observation-only run reproduced all 150 archived wide-start
samples and recorded the two DM1 projection neurons and 25 lateral
horn neurons. The mean DM1 firing per neuron was 128–199 Hz across
half-second bins. The stock PD2a1/b1 cells remained active throughout.
PV5a1 fired twice in the first half-second and was subsequently silent.
Applying the fitted DM1 synaptic dynamics to the same recorded inputs
increased the first-bin PV5a1 count to 42. Using the authors' measured
conductance scale per mean matched contact also reduced later
PD2a1/b1 output to one spike over the remaining 2.5 seconds. A separate
equal-integral replay preserved sustained PD2a1/b1 output. The
calibration needs a realistic upstream spike train before live
deployment.

The native MaleCNS loader built the brain and returned before applying
the configured `orn_depression` option. The existing FlyWire path
applied it. A test demonstrated the missing native call. Both loaders
now use the same receptor selection and configuration function when
the option is provided. The archived controller and frozen layouts
leave the option unset. A matched three-second development test used
the published 0.22 resource use and 0.893-second recovery fit from DM6
and VM2 as a shared setting across 2,635 ORNs. The two DM1 relay cells
went from 199 to 29 combined spikes in the first half-second and were
silent for the rest of the diagnostic. Each of the two forward readout
groups produced two spikes, all within the same half-second. The
minimum antenna-to-food distance was 10.08 mm versus 10.11 mm in the
matched reference. Neither arm contacted food or ate. This leaves the
stock configuration in place and supplies no held-out benchmark result.
The measured depression fit is from two receptor channels. Applying it
to every ORN and every outgoing synapse was a development assumption.
[Measured ORN synaptic depression, Figure 1C](https://doi.org/10.1038/nn.3895)

#### Sustained inhibition at the first odor relay

The author's Supplementary Figures 3 and 5 provide a unitary
synaptic-current waveform and a recorded series of responses to a dense
odor stimulus. A raster reconstruction of the published rate model
reduced the voltage error to the measured disinhibited projection
neuron response from 12.16 mV with the fast current to 8.78 mV with
both currents. Correlation increased from 0.47 to 0.92. The reconstruction
overestimated absolute voltage during the onset, and the published slow
component was fit to the same recordings. The raster resolves about
16 ms per column and mainly constrains the time course in this check.
[Supplementary recording figures](https://authors.library.caltech.edu/records/wnpx1-kdy11)

The two native DM1 projection cells received direct input from 71 and 74
DM1 receptors. A replay matched all original spikes and the sampled states
within 1.71 × 10⁻¹³ mV before replacing those connections. Transferring the
published fast and slow synaptic fits from other glomeruli produced firing
only in the first half-second when the simulator cleared synaptic
currents at each spike. Letting the measured currents decay continuously
increased the onset to 162 combined spikes, with none after 0.5 s. The
separate fit to sustained odor responses produced 401 and 151 spikes in
the first two half-second windows with continuous currents, then stopped.
Other inputs came from the original recording in both cases. These replays
give no behavioral credit.

A separate reconstruction used the measured 20 ms and 2 s odor pulses
from Figures 6 and 7. A single inhibition gain was estimated from the
published short-pulse resource curve using a 25 ms alpha filter. On the
separate 2 s pulse it predicted a late-to-peak depolarization ratio of
0.77 with inhibition and 0.32 when blocked, versus 0.69 and 0.48 measured.
The intact long-pulse shape had 1.83 mV RMS error after aligning the
baseline. The reconstructed intact short response remained too wide
(145 versus 78 ms above half peak). The filtered recorded local-neuron
mean fell from a 20.2 Hz early peak to 3.5 Hz late in the long pulse.
The experimental pulse and simulated food plume have different doses
and stimulus histories.

The archived spike data cover 5,094 of the 5,097 annotated GABA contacts
onto the monitored DM1 receptors. The contact-weighted presynaptic rate
was 268.5 Hz in the first half-second and 262.0–264.5 Hz in each following
half-second. These cells therefore supplied a sustained inhibitory input
in this simulation. In the published different-glomerulus odor assays,
local neuron excitation peaked early and faded, and terminal inhibition
acted with a slower time course. Native weight rows onto odor receptors
act on the receptor neuron's membrane. The simulation has no terminal
release control driven by those contacts.
[Measured local neuron and terminal dynamics](https://doi.org/10.1038/nn.3895)
[Presynaptic locus](https://doi.org/10.1038/nature06864)

The observation-only repeat matched all 150 archived body and neural
windows. Its exact input replay covered 18 local neurons and 25,973
incoming rows. These neurons supply 4,935 of the 5,097 contacts to the
DM1 terminals. The stock replay matched every spike, with state error
below 5.69 × 10⁻¹³ mV. The four largest sources of GABA contacts received
27–31% of their excitatory impulse directly from receptors. The largest
excitatory input by cell type came from lLN2T_a. Reducing direct receptor
input with the published local-neuron depression parameters left the
late contact-weighted rate at 234–245 Hz. In the replay that preserved
total receptor impulse the late rate was 260–262 Hz. Removing all direct
receptor input left late rates of 230–238 Hz. Omitting lLN2T_a alone
left 231–237 Hz, and omitting lLN2T_a together with lLN2X inputs
brought the rate from 160 Hz in the first window to 89 Hz in the last.
These are source attribution probes with other inputs held fixed. They
identify multiple local sources of sustained excitation and leave the
underlying synaptic kinetics to be verified.

#### Recurrent replay of the local odor circuit

An observation-only repeat of seed 24411 recorded all 150 matching
windows for 57 cells. The recurrent replay recomputed activity within
the selected circuit across 1,597 internal connections. All original
spikes matched with a maximum sampled-state error of 5.69 × 10⁻¹³ mV.
With all boundary arrivals removed at 0.75 s, every recorded group
was silent after 1 s even while internal connections stayed active.
The circuit as sampled requires input from outside the recorded set.

The published receptor-to-local-neuron fit uses 25% depression per
spike with a 1.566 s recovery. Applying it to mapped receptor inputs
reduced the last half-second contact-weighted inhibitory rate from
265 to 236 Hz. Transferring the same kinetics to the selected local
excitatory-to-inhibitory connections reduced it to 30 Hz. That transfer
is an assumption. Substituting equal-integral 25 or 100 ms inhibition
between recorded inhibitory cells instead left the final rate at about
164 Hz. These are time-constant sensitivities based on the measured
direction of the effect. The published inhibitory traces do not give
those constants for the named cell types.
[Measured local-neuron inputs](https://doi.org/10.1523/JNEUROSCI.3887-15.2016)

No combined replay sustained an intermediate projection response.
Adding the receptor currents fit to pharmacological data and the local
depression gave 175 Hz mean DM1 firing in the first half-second and zero
thereafter. Using currents fit to odor responses instead gave
403, 372, 370 and 145 Hz, then zero in the last two windows. A
depression model that reduces local inhibitory firing can still
distort timing in the relay. The lower local firing rate by itself
does not establish a candidate for live navigation.

In the archived recording, lLN1_bc supplied the largest excitatory
input from outside the 57-cell set to lLN2T_a and to each of the four
recorded lLN2X types.
Restricting internal excitatory pair strengths to a conservative
3 mV upper envelope for a four-spike approximation of the published
100 ms stimulation did
not reduce the late inhibitory rate in the smaller circuit. The
recorded contacts are from a different fly, and the paired recordings
include electrical coupling. Running existing antennal-lobe feedback
scales of 0.6 and 0.3 in the reduced chemical circuit left 241 and
198 Hz at the end. The earlier FlyWire physiology assay also included
electrical coupling. Those settings cannot establish a behavioral pass
under the current native controller.
[Paired local neuron recordings](https://doi.org/10.1016/j.neuron.2010.08.025)
[MaleCNS lLN1_bc connections](https://reiserlab.org/celltype-explorer-drosophila-male-cns/types/lLN1_bc.html)

Expanding the recording to 99 cells included lLN1_bc and four additional
upstream populations. The new capture again matched all 150 archived
windows. The replay matched every spike and voltage within 6.56 × 10⁻¹²
mV over 5,150 recurrent connections. In this larger circuit, removing
every boundary arrival at 0.75 s left the contact-weighted inhibitory
rate at 227–240 Hz throughout the final two seconds. Stopping internal
arrivals as well silenced the circuit. This establishes that the
expanded simulated circuit can sustain high local firing after its
incoming activity has stopped.

In the isolated circuit, removing excitatory lLN1_bc output at 0.75 s
stopped sustained firing. Removing only connections within that cell
type left 211 Hz in the final half-second. The excitatory path includes
other local types, so filtering lLN1_bc connections to itself did not
break it. The conservative 3 mV pair ceiling left 171 Hz. The existing
0.6 and 0.3 feedback scales left 168 and 30 Hz respectively after
boundary input was removed. With the original inputs still present,
the same scales left 255 and 185 Hz. These results motivate measuring
the response to odor withdrawal in the whole CNS using the original
settings and the historical 0.3 feedback setting. No local connections
were removed from the embodied controller.

The first two whole-CNS withdrawal assays delivered the same archived
odor receptor rates to 2,226 receptors for 0.8 s. They removed external
stimulus entirely for the following 1.8 s and preserved neural state.
In the stock arm, lLN1_bc and lLN2F_b averaged 294 and 235 Hz per cell
in the last half-second. The 0.3 chemical feedback arm reduced these
to 210 and 106 Hz. Both retained substantial local activity without
external input, and both had zero DM1 spikes in that final window.
Neither assay produced forward readout activity during the stimulus.
The chemical scale cannot resolve the recurrent activity by itself.
The historical FlyWire physiology setup also had electrical coupling,
which the chemical-only comparison omitted.

The third MaleCNS assay combined the same 0.3 chemical scale with the
historical electrical setting of 4.0. The simulator instantiated 21,985
electrical pairs between putative excitatory local neurons and projection
neurons. Across all three arms the archived input was identical for 40
windows, followed by 90 windows with zero external input and no state reset.

| Mean spikes per second per cell | Stock | Chemical 0.3 | Chemical 0.3 and electrical 4.0 |
| --- | ---: | ---: | ---: |
| DM1 projection neurons during odor | 177.5 | 204.4 | 187.5 |
| DNg97 during odor | 0 | 0 | 1.88 |
| DNg100 during odor | 0 | 0 | 5.63 |
| lLN1_bc in the last 0.5 s | 294.4 | 210.4 | 0 |
| lLN2F_b in the last 0.5 s | 235.0 | 105.5 | 0 |

The combined setting retained a DM1 odor response and ended the
self-sustained firing in all four monitored local populations in this
assay. Early DNg97 and DNg100 activity makes this setting a candidate
for a matched wide-start development trial. Their first nonzero windows
were 0.66 and 0.50 s, respectively, during the input pulse. The assay
had no body, food contact, or behavioral success criterion. The electrical
pairs are a physiology-based model approximation, and a separate
electrical-only arm has yet to be tested. These results do not establish
sustained forward travel or completion of either serving.

The matched live-body development comparison on seed 24411 completed
all 150 windows in each arm. The two trials used identical source,
initial position and heading. The combined odor settings were the only
behavioral configuration change. The two DM1 projection neurons
produced 995 spikes in the stock trial and 1,087 with the combined
setting. Neither DNg97 nor DNg100 fired in either trial, and both sent
zero forward drive. Net yaw fell from 14.26° to 4.95°, and the closest
antenna distance rose from 10.109 to 10.426 mm. Neither trial had foot
contact, mouth contact, or a finished serving. Under the whole body's
sensory inputs, the odor projection response persisted without recruiting
the forward readout. The combined setting remains a development probe.

#### From the lateral horn to descending walking commands

Kim et al. found that silencing PD2a1/b1 impaired sustained upwind
walking at lower stimulus intensity, while silencing PV5a1 impaired
the transient upwind surge after a stimulus increase. The published
assay establishes these roles in upwind movement and leaves the route
to particular walking command neurons open.
[Published perturbations and paired recordings](https://doi.org/10.1016/j.cub.2025.05.051)

The pinned MaleCNS graph contains 1,195 simple three-edge routes from
these lateral horn neurons to DNg97 or DNg100 with at least five
contacts per edge and known modeled signs. It contains no one- or
two-edge routes meeting that floor. The native runtime graph retains
all 1,195 routes. The five-contact floor defines the recorded slice.
Weaker contacts and longer paths remain outside this route selection.

An observation-only recording matched the first 75 windows of the
stock wide-start development trial. The recurrent replay monitored 185
cells, including the 152 route intermediates. It recomputed 3,820
connections among the monitored cells and used recorded DM1 spikes and
the original inputs from outside the slice. The stock replay matched
every spike and sampled states within 9.19 × 10⁻¹² mV.

The measured target-specific synaptic kinetics increased PV5a1 output
from two to 109 spikes with equal integrated projection input, or to 45
spikes when scaled by donor contact counts. The same two comparisons
changed PD2a1/b1 from 217 to 184 or 54 spikes, respectively. Neither
walking group fired in either case or in the contact-scaled variants
applied to one family at a time. The equal-integral comparison altered
DNg97 sampled voltage by up to 2.99 mV in absolute terms, but its peak
sampled voltage was unchanged. In the strongest all-excitatory route
from PD2a1 to DNg97, CRE011 and LAL081 produced 39 and two spikes.
The two LAL081 spikes supplied 2.2% of the recorded excitatory impulse
into that DNg97 cell. The measured timing of these odor inputs alone
does not recruit the forward commands in this recurrent slice. Its
boundary inputs are fixed and the result supplies no behavioral credit.

#### Chamber transport with published motor timing

Sui et al.'s Fig. 1e data record one motor neuron at a time with
synchronized films of the cibarial chamber. Reanalysis used their
recording windows and event detection thresholds. Fourteen recordings
cover the four pump motor classes. For a mechanical positive control,
one representative cycle per recording was chosen by proximity to that
recording's median period, spike count and phases. Cycle timing was
aligned to observed chamber minima. Combining the four classes across
recordings gave 128 synthetic four-motor inputs. They are phase-aligned
composites from different flies. They are not simultaneous four-neuron
recordings. Each composite was replayed for three cycles at four offsets
relative to the current 20 ms control boundary.
[Published feeding recordings](https://doi.org/10.1038/s41593-026-02412-y)
· [Authors' Fig. 1e data](https://github.com/Junjie-Yi/Motoneurons-generate-motor-sequences-via-a-feedforward-disinhibition-cascade/tree/c2f846ffcaf32f5f4ad215262ac877fbb69b5fc0/fig1e)

With a continuously wet inlet, the stock 20 ms spike-presence model
swallowed liquid in 440 of 512 replays. Across the four bin offsets the
counts ranged from 102 to 120 of 128. Keeping individual spike times,
then applying the existing offline episode model with assumed 10, 20,
and 40 ms muscle pulses, gave 512, 496, and 492 positive wet replays.
All corresponding dry controls aspirated and swallowed zero. Chamber
liquid plus cumulative swallowed volume equaled cumulative aspiration
in every replay. These tests show that the chamber can transport liquid
and that the coarse time bins can erase transport in some phase patterns.
The pulse durations were sensitivity settings. No duration was fitted
to the recorded chamber motion or enabled in the live controller.

Separately, reconstructing the archived near-food geometry at the
physics timestep verified two open, wet inlet intervals of 1.8 and 2.0
ms. With the model's 91 ms full-power fill time, the 3.8 ms total inlet
exposure bounds aspiration at 0.0418 chamber volumes even if maximum
expansion were available the entire time. Continuous exterior contact
peaked at 64.9 ms. The timed motor control does not overcome those
geometry limits. No synthetic spikes were supplied to an embodied
trial or counted toward a bout.

The development option `native_pharyngeal_spike_timing` takes exact
MN12/MN11 spike offsets from the 0.1 ms FastBrain clock. In a native
next-window run, each offset is preserved relative to the command's
body window. Muscle activity starts at that offset and can continue
into the next window. The saturation rule, nominal 20 ms duration,
and chamber stroke times are unchanged. This is a timing correction
with an assumed pulse duration. It remains opt-in pending a matched
embodied comparison.

The option continues to gate intake on the measured inlet geometry.
The independent audit matches each recorded motor's timestamps to
its spike count, reconstructs the muscle pulses, and tracks mixed
liquid by serving through every expansion and compression segment.
The physics-cadence audit includes windows where a filling muscle
remains active from an earlier spike. A controlled end-to-end test
checks a 15 ms motor offset, transport across a window boundary,
and rejection of a timestamp between neural ticks. The original
archived 20 ms traces still reproduce their measured transport.

The matched live-body check ran both timing modes for 150 windows on
development seed 24405. Body poses, neural spike counts, and applied
commands matched throughout. The timed path's 37 motor spikes agreed
with an independent spike-time reader. Under the older point-contact
proxy, both arms held contact for 0.30 s. The legacy and timed versions
aspirated 0.440 and 0.452 chamber volumes and swallowed 0.151 and 0.166
respectively. Both finished with zero verified bouts. These trials
verify the live timing path within reach and use the earlier contact
proxy without an articulated liquid inlet.

In a separate body-only replay of the timed run, the recorded 14 MN7
spikes drove the existing articulated lobes. The replay retained the
same recorded leg, neck, extension and pump commands. With the mouth
floor collider enabled, the longest exterior contact was 0.419 s.
Without it the longest contact was 0.4211 s. The largest signed lip
gap was 7.83 µm in both versions, but neither recorded any interval
with an open, submerged inlet. All 59.9 ms of filling muscle activity
therefore occurred without a wetted inlet and both replays returned
zero aspiration. This distinguishes sustained exterior contact from
liquid access at the mouth. The recorded commands came from the older
body and have yet to be reproduced in the live articulated body.

The adult *Drosophila* anatomical atlas shows six pseudotracheal
grooves on each inner labellar lobe. The current articulated model
has one central inlet check and no representation of those grooves.
The source identifies a specific fluid collection surface to model.
Any replacement needs physical contact at the exposed intake surface
and a fluid path to the chamber, with dry and outer-face contact controls.
[Adult fly anatomy, Figures 26–28](https://doi.org/10.1093/genetics/iyae129)

#### Flat-ground leg mechanics during mouth contact

The stock physical replay matched all 150 body and mouth-geometry
windows in the earlier articulated pivot trial. FlyGym detected no
stumbles or retractions over its 30,000 physics ticks. Disabling the
stumble correction reproduced identical motion and mouth contact.
The rough-terrain reflexes did not contribute to this archived loss
of contact. [NeuroMechFly v2 controller](https://doi.org/10.1038/s41592-024-02497-y)

Two body-only trajectory changes kept the recorded neural commands,
leg phases and adhesion schedule. Both moved nominal stance height
toward each leg's median stance height while preserving horizontal
foot targets. One tapered the correction inside stance. The other
applied it throughout stance and blended it into the adjacent swing.
At the nominal amplitude the latter left no more than 1.35 µm of
stance-height variation per trajectory, with horizontal target error
below 1 µm. In the body replay, torso-height variation over the contact
period was 129.5 µm stock, 129.2 µm with the tapered fit and 121.2 µm
with the full stance fit. Their longest exterior contacts were 64.9,
66.6 and 63.2 ms respectively. All three recorded four separate
contact episodes. These changes do not sustain contact on the archived pivot.

#### Liquid contact at the labellar grooves during filling

Six projected groove paths per lobe were traced from the ventral micrograph
in atlas Figure 27b. The scale bar gives projected straight lengths of
43.8–73.2 µm. The bilateral layout was fit to the current approximate
ellipsoid surfaces and checked at the 0.1 ms physics timestep in the
recorded-motor replay with the mouth floor collider. The longest continuous
interval with groove contact was 0.4168 s. At least one sampled
groove was in contact with liquid for all 59.9 ms of recorded filling effort.
[Adult fly anatomy, Figure 27](https://doi.org/10.1093/genetics/iyae129)

The maximum signed opening during simultaneous groove contact and filling was
1.51 µm. With the model's 5 µm exposure threshold, the replay transported zero
liquid. An upper-bound sensitivity test assuming instantaneous fluid access
through any wetted groove at any positive opening gave 0.248 chamber volumes
aspirated and 0.091 swallowed. The projection supplies approximate locations.
Actual groove depth, exposure clearance, and hydraulic conductance remain
unmeasured. Neither sensitivity setting supplies a verified meal or changes
the live controller.

All 14 recorded MN7 abductor spikes were on the left. In this replay the last
abductor spike was recorded in the 2.10–2.12 s window and filling effort
first reached the body at 2.3271 s. In the published 200 fps example, the
labella visibly start to spread 10 ms after contact and are spread by 20 ms.
The timing difference motivates checking whether contact feedback in the
live articulated body recruits the opening muscles during filling.
[Measured contact-evoked labellar spreading, Figure S1](https://doi.org/10.1126/sciadv.aaw5141)

The follow-up on development seed 24405 enabled the articulated lobes,
their floor collision and their physical inlet on the otherwise matched
three-second timed-pump run. The live loop finished with no wet mouth or
inlet windows, no active filling windows, no intake, and zero bouts. The
independent watcher matched both recorded pump spikes across all 150
samples. A body replay matched all 150 poses and reconstructed zero
surface, inlet or groove contact across 30,000 physics steps. The live
brain emitted eight left and zero right MN7 spikes, with the last in
the 1.58 s window. The earlier point-contact run recorded 12 positive
bristle input windows on each side. In the articulated run neither side received
bristle input, and the reported minimum mouth height was 0.133 mm versus
0.021 mm in the point-mouth run. These heights use each mode's own
geometry measure. The first recorded spike-count difference appeared at
0.88 s and the first applied stride difference at 0.96 s. The two body
trajectories have already diverged when the older point-mouth run reaches
food. The result identifies a closed-loop approach and contact failure
upstream of the dry inlet. This development configuration changes all
three articulated-mouth features together and does not isolate which
change initiates the divergence. The initial sensed odor already differs
by less than 0.00001 in the simulator's plume units, and the first bristle
signal difference comes later, at 2.16 s. The opening failure in the
fixed-motor replay and the failure to reach the food in the live
articulated run both remain before sequential feeding can be verified.

#### Conserving the original mouth inertia during articulation

A crossed replay applied the two complete 24405 motor recordings to four
body variants, changing distal articulation and mouth–floor collision
independently. It reproduced both original bodies. The point-mouth motor
recording brought the articulated lobes into liquid at sampled boundaries
from 1.76 to 2.52 s with the floor collider, and to 2.54 s without it.
The motor recording from the live articulated trial had no contact
windows in any of the four bodies. The colliders made no mouth contact
during startup settling. The loss of contact in the live trial follows
the changed neural commands and cannot be reproduced by toggling the
floor collider alone under fixed motor output.

On the articulated body with the collider, swapping in only the
point-run proboscis-extension commands restored the 1.76–2.52 s
sampled contact interval. Swapping only the neck, stride, or lobe
commands did not restore contact. Swapping both neck and extension
gave two shorter contact intervals. This isolates the shared extension
drive as the critical difference in those recorded commands.

The bundled mesh already supplies the haustellum's mass and inertia. The
articulated model kept those properties on the parent and added two lobe
bodies. FlyGym's compiler clamped each lobe's specified mass from
`3e-7` to `1e-6` in model units, while keeping the inertia calculated
for the smaller mass. The two clamped masses increased the combined mouth
mass by 24.7%. Recomputing coherent lobe inertias alone gave nearly the
same initial antenna displacement as the original articulated body.
Partitioning those masses and inertias from the parent retained the
original total mass, center of mass, and inertia tensor when the lobes
are closed. This reduced the settled antenna displacement relative to
the point-mouth body from 0.83 µm to 0.0017 µm in this development layout.

`native_labellar_inertial_partition` selects this body correction in the
live simulation, transport audit, and interactive replay. The lobe
dimensions are still approximations. The option does not use food
coordinates or modify neural, motor, contact, or intake rules. A body
test independently sums the inertias in the parent coordinate frame and
verifies that the lobes still move when actuated. The option is opt-in
and is absent from the frozen confirmation settings.

In the live matched development trial, the partitioned body recorded
39 wet mouth windows versus zero before the correction. The independent
0.1 ms replay reproduced all 150 poses and measured an uninterrupted
exterior-contact interval from 1.7522 to 2.2390 s (0.4868 s). The prior
point-mouth recording and the corrected live run also matched in the
pump probe through 1.74 s. The corrected run emitted two MN12D filling
spikes late in the trial and no leading MN12V spikes. Its last opening
spikes were in the 2.58 s window, all on the left. All 40 ms of actual
filling effort coincided with contact at projected groove locations.
The signed opening was nonpositive throughout that overlap. There
was no exposed wetted inlet, aspiration, swallowing, or verified bout.
The independent watcher matched all 59 recorded pump spikes. This
restores sustained physical exterior contact in one near-food
development layout. The native two-serving benchmark remains pending.

#### Neural inputs during sustained mouth contact

An observation-only repeat of the partitioned 24405 trial reproduced
all 150 archived trajectory and pump samples. A recurrent replay of
the recorded arrivals reconstructed every spike in the monitored
subcircuit, with maximum sampled state error of 2.84 × 10⁻¹⁴.
Across the first 0.4868 s of physical mouth contact, the left and right
bristle groups fired 310 and 211 spikes. Neither side's MN7 labellar
openers fired in time to actuate within that interval. The recorded
bristle arrivals delivered 823.9 units of summed excitatory weight to
the two left MN7 cells and 17.9 to the two right cells. These sums
measure received spikes weighted by the model synapses.

In the local replay, omitting direct GNG054 and GNG462 inhibition into
MN7 produced ten left opener spikes in the first contact interval.
Omitting all direct MN7 inhibition produced 22 left spikes across the
same interval. The right cells stayed silent in both cases. Removing
direct inhibition from the GNG472 opener input or the GNG174 pump
input also left those groups silent during contact. Omitting all direct
inhibition from the filling motors recovered three early MN12D spikes.
Both leading MN12V cells remained silent. These sensitivity tests
change only the recorded subcircuit and supply no behavioral credit.

The pinned atlas contains 202 direct ipsilateral `BM_Taste` contacts
onto the left MN7 pair and five onto the right pair. Every one of those
205 contacts is represented in the loaded graph. The only untyped
right `MxLbN` input onto right MN7 supplies one additional loaded
contact. This checks the local loader for the observed side difference.
Physiology reports direct bristle excitation of a bilateral opener
pair. The comparison leaves differences in anatomical coverage,
cell matching, and physiological synapse strength unresolved.
[Bristle-to-motor physiology, Figure 6](https://doi.org/10.1126/sciadv.aaw5141)

Digitizing the solid fitted response in Zhou et al. Fig. 1F gives
approximately 142 Hz at the 10 µm deflection where the model sensor
currently saturates. The comparison uses a rounded 140 Hz input
instead of the original assumed 60 Hz. The remainder of the sensor
model still uses the normalized mechanotransduction current shape in
Fig. 2E and a 25 µm virtual reach. This calibrates one effective
firing-rate parameter in a development trial. [Bristle measurements](https://doi.org/10.1126/sciadv.aaw5141)

The two development manifests differ only in the bristle rate. The
body trajectories first differ at 1.96 s, after the sensory and
spike records first differ at 1.90 s. Observed bristle spikes from
1.76 through the 2.20 s input window increased from 521 to 1,473. Both
conditions emitted two MN12D spikes. In the 140 Hz run they came near
1.944 and 2.080 s, compared with 2.916 and 2.939 s in the 60 Hz run.
Neither run recruited MN7 during sustained contact or filling. Each
recorded twelve left MN7 spikes overall and zero right spikes.

The 140 Hz live run recorded 23 wet surface windows and zero wet inlet
windows, with zero aspiration, swallowing, or bouts. Its independent
0.1 ms body replay reproduced all 150 poses and measured 0.4859 s of
continuous exterior contact. All 40 ms of filling effort overlapped wet
projected grooves. The largest signed opening during that overlap was
0.611 µm, below the model's 5 µm exposure threshold. Even the
instantaneous-access upper bound for any positive opening gave zero
swallowing. The measured increase in bristle drive advanced filling
into the first sustained contact interval on this development trace.
Opening and transport remain unresolved. Production defaults and
the frozen 30-second cohort are unchanged.

#### Loss of forward command despite odor and upwind alignment

In the archived 30-second active 24411 development trace, the fly
spent 165 of the final 1,000 windows within 30° of upwind. The
longest continuous interval was 26.74–30.00 s, with a median
concentration of 0.1246 in simulation units on the stronger antenna.
Applied forward drive stayed at zero throughout that interval. The
matched blind development fly never reached the same heading band
in the final 20 s and registered 27 forward windows during that
period. The active trace therefore contains a sustained failure to
advance even with odor present and a usable body heading. The two
arms follow different trajectories, so this comparison cannot isolate
an effect of odor on the forward cells.

The archived heading-cell readout contained at least five EPG
spikes in 17 of 30 one-second bins and in three of the final 15
bins. The average left–right phase agreement cosine was 0.117
across the 13 bins with spikes on both sides. The reconstruction
used the pinned atlas bridge labels and the published EPG ordering.
This trace provides too little late activity to establish heading
tracking accuracy or attribute the forward outage to the compass.
[Published EPG ordering](https://pmc.ncbi.nlm.nih.gov/articles/PMC10759448/)

An observation-only repeat from the archived whole-CNS source
snapshot recorded incoming spikes at the original 0.1 ms resolution.
In the first 125 matched body and neural windows, a recurrent replay
reproduced every DNg97 and DNg100 spike with maximum sampled state
error of 2.84 × 10⁻¹³ mV. With the upstream spike trains fixed,
omitting the VES089 pair's direct input to the four forward cells
removed all four early DNg100 spikes and two of the four DNg97
spikes. Omitting the VES005 input alone removed the isolated 2.1717 s
DNg97 spike. This establishes a contribution from those inputs in
the recorded local circuit. The replay made no changes to the live
controller or the benchmark.

In the pinned graph, the strongest excitatory input type to both
VES089 cells was CL319, and LC18 supplied 444 and 614 predicted
cholinergic contacts to the left and right CL319 cells. The selected
compass groups also had two-edge excitatory routes to VES089,
including PFL3 through LAL193. PFL3 supplied 324 right and 377 left
cholinergic contacts directly to VES005. The selected DM1/2/4 odor
projection types and three lateral-horn groups had no direct or
two-edge route to VES089 at the search threshold of five contacts
per edge. These anatomical paths identify candidate inputs and
leave their late functional recruitment open.
[VES089 atlas](https://reiserlab.github.io/celltype-explorer-drosophila-male-cns/types/VES089.html)
· [CL319 atlas](https://reiserlab.github.io/celltype-explorer-drosophila-male-cns/types/CL319.html)

In the adjacent 4.68–6.68 s and 6.68–8.68 s intervals, DM1_lPN
spikes rose from 454 to 535, LHPD2a1 from 142 to 184, VES089 from
two to three, and CL319 from five to eight. DNg97 and DNg100
went from one and two spikes to zero in both groups. The summed
excitation changed by −2.9% for DNg97 and +4.2% for DNg100.
Summed modeled inhibition fell by 2.3% and 2.1%, respectively.
VES089 remained active after the cutoff and accounted for 463.4
units of summed DNg100 excitation in the second interval. These
counts and weights leave the timing and target cell of each input to
be tested at the neural integration step.

The completed 10 s repeat matched all 500 archived windows, including
position, yaw, sensory inputs, applied drive, and the original spike
counts. A recurrent replay of all monitored cells matched the exact
spikes with a maximum sampled state error of 7.39 × 10⁻¹³ mV. Across
the full four-cell replay, omission of VES089 alone reduced DNg97
from nine spikes to two and DNg100 from ten to one. Thus VES089
contributed strongly to the early bursts even though it kept firing
after the walking command cut out.

A 0.1 ms state reconstruction found paired VES089 arrivals at
6.6704 and 6.6707 s, immediately before the last burst of both DNg100
cells. Another pair arrived at 8.5838 and 8.5850 s. Across the 20 ms
following the first arrival in that later pair, the DNg100 voltages
peaked at −57.65 and −56.90 mV, well below the −45 mV threshold.
At the second late arrival, both cells' modeled inhibitory states
were over six times their values at the second arrival in the last
successful pair. This is a momentary effect at the receiving cells
despite a small fall in summed inhibition across the two-second
interval.

Substituting recorded excitation, inhibition, or both from the
earlier two-second interval did not recover any forward spikes in
the inner 1.96 s of the later interval. Omitting direct modeled
negative inputs from GABA-tagged cells in that later interval gave
22 DNg97 and four DNg100 spikes. Omitting the corresponding
glutamate-tagged inputs in isolation yielded zero. In a recurrent
four-cell replay, omitting GNG127, GNG114, GNG031, and AN00A006
inhibitory inputs together after the cutoff restored one spike in
each of the four forward cells following the 8.58 s paired arrival.
No individually tested input omission restored either DNg100 cell.
These fixed-upstream perturbations test whether the late inputs are
sufficient to hold the walking neurons below threshold in this
model. The interventions supply neither a physiological correction
nor evidence that the fly is walking or finishing a meal. The next
step is to test the inhibitory timing or its recruitment against
independent evidence before changing the live controller.

#### Inhibitory onset and synaptic state across spikes

The four-cell walking replay and the near-food mouth-motor replay
matched the original spikes and sampled neural states before changing
the modeled timing. Advancing all direct inhibition by 1, 2, or 5 ms,
or delaying it by 1 or 2 ms, left both forward types silent after
6.68 s and both the MN7 openers and filling neurons silent during
sustained physical contact. A uniform 5 ms delay produced one new
bilateral walking burst near 8.59 s. Applying the delay to only
GNG127, GNG114, GNG031, and AN00A006 also recovered that burst and
one later DNg97 spike. With the 5 ms delay in the oral circuit, the
causal next-window motor times were 2.1732 s for the new opener and
2.2469 s for the new filling spike, about 74 ms apart. Filling began
7.9 ms after the first sustained contact interval ended. These tests
move the recorded inputs while retaining their count and summed
weight. The 5 ms setting serves as a sensitivity limit for these
recordings.

Cultured embryonic fly neurons had a mean 10–90% GABA current rise
time of 0.88 ms in the published wild-type comparison. A two-stage
filter matched that rise with the existing 5 ms decay. Reshaping the
recorded GABA-tagged inhibitory inputs this way yielded zero late
walking spikes and zero oral openings or filling spikes during
contact. This held both when matching the integral of an isolated
event and when matching its peak. Other transmitter streams were
unchanged. The measurements define a sensitivity test in the absence
of direct kinetics for these adult neurons.
[Fly GABA recordings, Table 1](https://doi.org/10.1523/JNEUROSCI.23-11-04625.2003)

The Shiu reset rule also clears incoming synaptic state on a spike
and discards arrivals during the 2.2 ms refractory period. The
comparison let incoming synaptic state evolve through that period
while still clamping the membrane. Retaining only excitation in a
recurrent slice yielded five late DNg100 spikes and no late DNg97
spikes. Late DM1 spike count rose from 667 to 2,352 in the same
replay. Retaining both excitation and inhibition yielded zero late
forward spikes. All variants left MN7 and the filling neurons
silent throughout the first 0.4868 s of sustained exterior contact.
These diagnostic results give no basis for a global reset change.
[Connectome point-neuron model](https://doi.org/10.1038/s41586-024-07763-9)
· [Synaptic conductance kinetics](https://doi.org/10.1162/neco.1994.6.1.14)

#### Under-traced mouth motor neurons in MaleCNS v1.0 (2026-12-04)

The live controller uses MaleCNS v1.0. Its own tracing labels mark several
oral motor neurons as incomplete, and their input synapse counts are far
below their other-side twins. Totals from the pinned weights table, all
partners: right MN7 openers 560 and 717 against 4,308 and 4,131 on the
left (both right cells "RT Hard to trace"); right MN9 633 against 6,358;
left MN11D 546 against 11,900 and 12,163; right MN11V 373 against 1,907;
left MN12D 807 and 753 against 10,094 and 1,032; right MNx02 (the
published MN12V match's twin) 2,003 against 6,510. The descending walking
and steering cells and the GNG premotor cells checked (DNg100, DNg97,
DNa01/02, CvN7, VES089, GNG054/170/174/462/472/557/585) are symmetric
within 25%.

FlyWire v783 has the same motor types nearly complete on both sides
(MN7/CB0762 5,688 and 6,468 left, 3,927 and 3,990 right; MN9/CB0701 5,886
and 5,579; MN11D/CB0700 6,813 and 6,223). FlyWire's deficit lies
elsewhere: its 37 right `BM_Taste` labellar bristle afferents have 4,784
output synapses against 34,816 for the 35 left ones, while the other
labellar mechanosensory classes (`BM_InOm`, `BM_Vib`, `BM_Ant`, `BM_Fr`)
are balanced. MaleCNS's right `BM_Taste` cells have 44,353 outputs. The
two atlases therefore lose different components on the right, which
explains why both showed fewer bristle-to-right-opener contacts (202 vs 5;
748 vs 45). These are tracing gaps, not evidence of a one-sided opener.
[MaleCNS v1.0](https://storage.googleapis.com/flyem-male-cns/v1.0/connectome-data/flat-connectome/)
· [FlyWire v783](https://zenodo.org/records/10676866)

`malecns_mirror_repair` (on by default since the owner's 2026-12-04 approval, D-FLY-1: "if not traced, it's fine to mirror"; set it to false for the map as published) gives each oral motor
neuron whose input total is below half the mean of its same-type
contralateral twins the twins' input edges, mirrored: each presynaptic
cell is replaced by its contralateral same-group cells (weight split
evenly) or kept when unpaired. Thirteen cells qualify: both right MN7,
right MN9, MN8, MN4a, MNx02 and MN11V, and left MN11D, both left MN12D,
MN4b, MN5 and MN10. Their totals after repair equal the twin means. The
owner approved the rule on 2026-12-04 (D-FLY-1).

A matched 3 s development pair on seed 24405 used the 140 Hz bristle
development settings on the plain published model (no diagnostic
presynaptic gains, standard synapses; `runs/mirror-repair/`). As
published, the left MN7 pair fired 82 spikes and the right pair zero;
the right lobe stayed at 0.004 rad. With `malecns_mirror_repair` the
left pair fired 104 and the right 118, and the lobes reached 0.309 and
0.356 rad. Neither arm brought the labellum onto the sugar: MN9 fired
once on the left and never on the right, so the proboscis did not
extend, and no pump or filling motor fired. Both arms opened the lobes
repeatedly without any mouth contact, which is itself unverified against
real behaviour. The earlier development runs that did reach the sugar
used the `numba diagnostic variant` backend with 2–4x gains on GNG232,
DNge080, LgLG3/4, LgAG2 and AN01B004; without them this scene gives no
mouth contact in 3 s. Picture: `docs/results/2026-12-04-mirror-repair-lips.png`.

#### Leg sugar does not reach proboscis extension (2026-12-04)

Brain-only probe, MaleCNS with the mirror repair, seed 1, 1 s of
Poisson input, no body (`runs/proboscis-probe/`). MN9 spikes (both
cells): no input 0; both foreleg LgLG4+LgAG2 at 120 Hz 0; all six legs
1; labellar LB3b/c at 100 Hz 46; forelegs plus labellum 60. Along the
published leg route (Tastekin et al. 2025 Fig. 9B: LgLG4 -> AN01B004 ->
Bract II -> Sink/Synch -> Roundup -> MN9) the foreleg input drove 2 of
6 AN01B004 cells (101 spikes) and stopped there: Bract I/II
(DNge174/DNge173), Sink (DNg61) and Roundup (GNG108) were silent. All
six legs also recruited GABAergic cells that inhibit MN9 (GNG130, 123
spikes; GNG180; GNG184).

Tastekin et al. propose LgLG3 (28-31 cells per foreleg, the most
numerous leg type besides LgLG1/2) as Gr5a sugar GRNs because their top
partner is Dandelion (AN13B002), a known sugar relay; the circuit binds
only LgLG4 and LgAG2. Adding LgLG3 did not help: forelegs
LgLG3+LgLG4+LgAG2 at 120 Hz gave 0 MN9 spikes; all six legs gave 4.
Source text read via Europe PMC (PPR1072256); bioRxiv blocks automated
reading.

Starvation: Inagaki et al. 2012 (Cell 148:583, PMC3295637, read) show
that starvation and dopamine raise sucrose-evoked calcium in Gr5a
terminals via DopEcR without changing GRN spike rates; bath dopamine
gave about 1.3-1.4x at 400 mM sucrose (Fig. 6F-G). The 1-day
wet-starved vs fed integrated response, read by eye from Fig. 6E, is
about 15 vs 5 at 25 mM, 123 vs 27 at 100 mM (ratio about 4.5) and 195
vs 160 at 400 mM, where the indicator saturates. Figure saved under
`~/.cache/fly-reembodiment/data/papers/inagaki2012/`.

Brain-only sensitivity (gain on every output row of the sweet GRNs;
note that `FastBrain.reset()` restores published weights, so a gain
must be applied after each reset): foreleg LgLG4+LgAG2 gave 0 MN9
spikes per second at 1.4x and 2x, and 10 at 4x. All six legs for 2 s
gave 1 (1x), 11 (1.4x) and 158 (2x). Adding LgLG3 lowered these
responses (its top partner, Dandelion, is inhibitory in MaleCNS), so the
circuit keeps the two types Tastekin et al. place in the appetitive
cluster.

#### Measured hunger restores leg-triggered proboscis extension

`taste_hunger_hours = 24` applies the Fig. 6E 100 mM ratio (4.5) to
every output synapse of LB3b/c, LgLG4 and LgAG2 (`hunger.py`; the leg
neurons sharing the labellar gain is an assumption). Shorter starvation
is refused because only the 1-day point is measured. Brain-only, 2 s,
measured input rates (120 Hz tarsal f5s, 80 Hz labellar L8), spikes in
MN9 / MN9+MN4a+MN6 / MN7 / MN11D+V / MN12D+MNx02:

| Sugar on | fed (1x) | 24 h (4.5x) |
|---|---|---|
| nothing | 0/0/0/0/0 | 0/0/0/0/0 |
| left foreleg | 0/0/0/0/0 | 76/118/0/0/0 |
| both forelegs | 0/0/0/0/0 | 37/64/30/6/127 |
| all six legs | 1/1/105/3/48 | 375/548/4/0/223 |
| labellum | 42/80/9/0/0 | 495/986/329/1297/24 |

The owner's choice of starvation time is card D-FLY-2 (default one
day).

#### Wind input reaches the mouth (2026-12-04)

Live 2 s near-food runs on development seed 24405 with the 24 h sweet
gain (`runs/taste-hunger/`): removing the labellar bristles or the odor
left MN9 at 1 spike and MN7 at 60-75 per side; setting
`wind_sense_hz = 0` silenced MN7 and raised MN9 to 17. In 6 s without
wind the proboscis reached 0.67 extension and the labellum came to
0.19 mm above the floor at 0.8 s, then the burst faded and the fly
turned in place; no contact.

Brain-only (seed 1, 2 s, 24 h sweet gain): JO zone E at 45 Hz alone gave
MN7 146 and GNG130 317 spikes. The route runs through antennal
grooming/head cells (DNge027, DNg12, DNge019, DNge044) to GNG557, which
drives GNG472 -> MN7 and GNG130 (GABA, the main MN9 inhibitor, CB0465 in
FlyWire). Dose (front wind / front wind + foreleg sugar), MN9 MN7
GNG130: 5 Hz 10 6 7 / 33 2 126; 10 Hz 10 32 88 / 21 73 205; 20 Hz 3 136
290 / 7 120 258; 30 Hz 2 152 301 / 8 135 300. DNa02 stayed at 0-10
spikes at every dose and direction. Yorozu et al. 2009 (Nature 458:201,
read) give zone E calcium responses from 0.005 m/s and wind-induced
walking arrest at 0.7-1.6 m/s, but no JO spike rates; the encoder rate
remains hand-set. Owner card D-FLY-3.

Walking on development seed 24411 (6 s, plain model, repair, 24 h sweet
gain): path 1.03 mm with wind, 1.58 mm without; the forward drive was
above 0.01 in 7 and 46 of 300 windows. Walking toward a food 10 mm away
remains the main gap.

#### With all feet on sugar the brain reaches, opens and pumps, but never fills (2026-12-04)

Development layout (seed 24405, first serving moved under the fly so all
six feet start on it, wind input off, 24 h sweet gain, 6 s): the
labellum was on the food in 199 of 300 windows, the mouth and inlet were
wet in 198 and 189, MN9 fired 465 times, MN7 959, MN11D/V 2,729, but
MN12D/MNx02 only 29 (fill active in 10 windows) and nothing was
swallowed. Brain-only (labellum + all legs, 24 h gain), filling fired
18 spikes in the first 0.1 s and then stopped while the pump stayed
tonic (40-90 per 0.1 s); adding the attractive pharyngeal GRNs PhG1a-c
and PhG10 (Tastekin et al.: Gr64e, VCSO/LSO #7) at a borrowed 80 Hz did
not restore filling. The published cycle (MN12V, MN12D, MN11V, MN11D;
doi:10.1038/s41593-026-02412-y) needs a repeating rhythm the silent LIF
model does not generate.

#### Walking diagnostic with tonic Bolt input (not a result)

An independent read (helper, read-only) found that DNg97/DNg100 receive
balanced anatomy but no active excitation: their excitatory partners
(Bolt CL203/208/210, PLP300m, PVLP137, VES089, LLPC1, VES005) are silent
without vision, leg feedback, compass activity or resting firing, while
the wind encoder drives DNge129 (GABA, the largest DNg100 inhibitor),
GNG031 and the moonwalker MDN. Diagnostic 30 s on seed 24411 with a
hand-set 10 Hz tonic input to the 32 Bolt candidates and wind input off:
path 14.6 mm, net approach 0.9 mm (10.53 -> 9.64 mm), forward drive
above 0.05 in 4% of windows, no upwind or odour-directed turning. Owner
card D-FLY-4.

#### Scoring the decision to eat, not swallowing (owner, 2026-12-04)

Owner: "You don't need to model swallowing. The only goal is to let fly
use brain to find food and decide to eat it, not how to eat". A meal is
therefore the existing brain eating rule (MN11D/V pump command with
sustained labellar contact for `eat_s`), without `native_pharyngeal_*`,
`native_labellar_inlet` or `native_labellar_surface_contact`.
Development layout as above (seed 24405, all feet on the first serving,
wind input off, 24 h sweet gain, 6 s): 4 verified meals at 3.22-4.82 s,
first serving finished; in all 80 eating windows the labellum tip was
on the patch (0.036-0.055 mm high, at most 0.54 mm from the centre).

#### Owner's success definition and the chemical-signal rule (2026-12-05)

Owner: "It counts if the fly receives sensory info in the sane way a real
one does when arriving the brain (what is before that doesn't matter,
still good to be realistic), and the brain able to sends order to legs."
Then: "chemical signals instead of created activities is right." Hunger
therefore enters only as real chemical signals at their real targets
with measured sizes; a tonic push into walk-start cells (the Bolt
diagnostic above) is excluded.

Literature check (helper, PMC full texts partly read): no measurement
of a hunger signal acting on DNa02, oDN1, BDN2, P9 or MDN was found.
Yu et al. 2016 (eLife, PMC5042652) and Yang et al. 2015 (PNAS,
PMC4413307) show starvation hyperactivity needs AKH acting on 2-4
octopaminergic SEZ neurons per side and octopamine, but give no firing
or calcium change and no downstream targets. Tsao et al. 2018 (eLife,
PMC5910021) give signs of hunger changes in MBON and DAN odour responses
(magnitudes in figures only). Sayin et al. 2019 (Neuron, PMC6839618):
24 h starved flies track odour 122 s vs 13 s fed; octopaminergic VPM4
suppresses tracking.

`hunger_hours` now also applies the measured smell gains (`hunger.py`,
Root 2011 / Ko 2015: DM1, DM2, DM4 up, DM5 down) to the MaleCNS receptor
neurons. Seed 24411, 6 s, wind input off, smell + sweet hunger 24 h:
forward drive above 0.05 in 62 of 300 windows (7-46 without smell
hunger), distance to food 10.53 -> 9.59 mm.

#### Hungry walking toward odour, 30 s matched pairs (development seeds)

Plain MaleCNS + mirror fill-in, measured smell + sweet hunger 24 h, wind
input off, no swallowing flags; distance to the first serving start ->
end, path length:

| Trial | With odour | Odour-blind |
|---|---|---|
| 24411 (walking-dropout layout) | 10.53 -> 7.61 mm, path 16.8 | 10.53 -> 10.23 mm, path 3.1 |
| 24000 (`sequential_settings`) | 10.14 -> 7.79 mm, path 13.8 | 10.14 -> 10.11 mm, path 2.3 |
| 24411 + lamina vision | 10.53 -> 6.99 mm, path 17.1 | not run |

Odour alone drives the walking: DNg97/DNg100 fired 92-109 spikes over
30 s with odour and 0 without. Mean speed was 0.46-0.56 mm/s, heading
toward the food on average (mean cos of heading minus food bearing
0.38-0.44). Real starved flies run about 12 mm/s during vinegar
(Sayin et al. 2019, Fig. 1B, mixed state). The DN-rate-to-speed
conversion (`span_hz` 25 Hz) is hand-set; no published rate exists for
these cells, so it was not changed. No meals: the fly did not reach
the food in 30 s.

Seed 24001 (`sequential_settings`): with odour 12.35 -> 17.11 mm (path
16.9), odour-blind 12.35 -> 12.44 mm (path 1.9). The odour makes the fly
walk but it barely turns: heading drifted from 1 to 18 degrees while
the food lay at about -135 degrees, so the approach on 24000/24411 came
from an initial heading that already pointed roughly at the food.
Steering toward the odour source is the missing piece.

Development test, labelled: the owner-approved separate compass model
(`cx_model.py`, now able to load MaleCNS annotations) writing into the
brain's PFL3 cells, with the wind sensors at a hand-set 5 Hz full scale
(D-FLY-3 option B), seed 24001, 30 s. The model computed a goal near the
wind direction and drove PFL3 left/right at about 11 vs 16 Hz, but the
fly turned only about 20 degrees in 8 s and ended 24.78 mm from the food
(initially 12.35). The PFL3 rates in that model are hand-set; Westeinde
et al. 2024 publish no firing rates in the text read (data on request).
The native-loop guard still forbids `cx_model`; the test added the parts
from outside and changes nothing by default.

Full development pilot (seeds 24000-24003, `runs/hungry-pilot/`,
picture `docs/results/2026-12-05-hungry-fly-smell-vs-blind.png`):

| Seed | With odour (mm, path) | Odour-blind (mm, path) |
|---|---|---|
| 24000 | 10.14 -> 7.79, 13.8 | 10.14 -> 10.11, 2.3 |
| 24001 | 12.35 -> 17.11, 16.9 | 12.35 -> 12.44, 1.9 |
| 24002 | 12.57 -> 15.08, 15.1 | 12.57 -> 12.82, 1.2 |
| 24003 | 10.42 -> 11.31, 16.5 | 10.42 -> 10.27, 2.4 |

Odour reliably makes the fly walk (13.8-16.9 mm vs 1.2-2.4 mm) but the
direction is set by where it happened to face; net approach 1 of 4. No
meals in any trial.

### Turn cells during the hungry pilot (2026-12-05)

The body does turn the fly from the brain's turn cells (left minus right
DNa01+DNa02 firing, Rayshubskiy et al. yaw mapping). In the four odour runs
(seeds 24000-24003, 30 s) the left DNa02 fired 28-42 spikes and the right
DNa02 0-4, whatever the left/right smell difference at the antennae (mean
contrast +0.16 to -0.01). Blind runs: 0-1 spikes. Observation, not a test
(AGENTS.md "Unbiased tests"): spikes were summed over moving runs, the smell
contrast changed throughout, there was no mirrored arm, and the left/right
smell input was not checked. It suggests odour switches on a weak (about
1 Hz) left-side turn signal; whether the brain compares the two antennae
needs the held-still left-only / right-only / both / none assay, not yet run
on MaleCNS. The left and right turn cells are equally traced in the map
(DNa02 input synapses 24,527 left vs 24,830 right), so the bias is not a
half-traced turn cell.
