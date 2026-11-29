# Track: ascending neurons tell the brain what the body is doing (2026-11-28)

Research doc step 5, gap 8. Real flies: ascending neurons (ANs) carry walking, resting, turning and proboscis
extension from the nerve cord to the brain (Chen et al. 2023, Nat Neurosci 26:682-695). The model's ANs get no
input, so the brain does not know the body walks or turns; the loop uses a hand-set 400 Hz x 2 mV background on
DNa01/DNa02 (`WalkingStateDrive`) instead.

## Short answer
- Built, opt-in, tested: `src/fly_reembodiment/ascending.py`, a Sense that drives AN groups from the body's observed
  speed and yaw rate (checked on the real FlyGym body: resting 0.07 mm/s, walking 17.5 mm/s, turns +-2.9 rad/s).
- The paper gives no firing rates and no FlyWire IDs, so the groups are matched by neuropil name only (low confidence)
  and the rate is hand-set (100 Hz).
- Both pre-registered tests were NOT MET. The matched walking group (AN_GNG) leaves DNa01/02 at 0 Hz, so it cannot
  replace `WalkingStateDrive`. Turn input reaches PEN_b asymmetrically but does not move an EPG compass signal.
  `WalkingStateDrive` stays.

## Sources (what was read)
- Chen et al. 2023, PMC10076225: read on PMC, the first ~100,000 of 196,551 characters (Abstract, Results, Figures 1-4
  text; fetched through a summarising reader, so numbers are as that reader reported them; the Methods were not read).
  Facts used: 108 driver lines screened, 70 kept, 247 ROIs, 157 analysed from 50 lines; walk ANs (SS29579) end in GNG,
  innervate T2 bilaterally; rest ANs (SS27485) almost only in AVLP; turn ANs (SS51046) end in GNG and WED (only turn
  ANs reach WED), innervate T1/T2 of one side, ipsilateral AN more active in a turn, both active in forward walking;
  PE ANs (SS31232) GNG; eye-groom ANs GNG; puff ANs (SS36112) AVLP; foreleg ANs GNG/AVLP/SAD/VES/IPS/SPS. Calcium
  imaging only: no firing rates; no connectome identities given; DNa01/DNa02 only as hypothesised partners of turn ANs.
- Not read: the rest of the paper, the FlyWire neck catalogue (PMC12222017), Schlegel et al. 2024 (PMC11446831).
  The AN labels come from the annotation table in `~/.cache/fly-reembodiment/data/flywire_annotations.tsv`
  (checked by hash in `brain/antennal_lobe.py`).

## Matching (`ascending.MATCHES`)
In the model: 2,317 ascending-class neurons (super_class ascending 1,736 + sensory_ascending 581 with cell_class AN
in the table; the group sets below are a subset). Annotation names are AN_<neuropil>_<n>, with no behaviour label.
| Group | Rule | n (left/right) | Confidence |
|---|---|---|---|
| rest | cell_sub_class AN_AVLP | 189 (92/97) | low; also holds puff neurons |
| walk | cell_sub_class AN_GNG | 653 (304/349) | low; PE, eye-groom, other types end in GNG too |
| turn | cell_type names WED | 24 (12/12) | low-medium; only neuropil unique to one class |
| pe | cell_type names PRW | 17 (8/9) | very low; PRW is our guess, not the paper's |
Eye-groom, foreleg, puff and MAN (moonwalker) groups are not matched or driven.
Side: annotation `side` is taken as body side; UNVERIFIED.

## The part
`AscendingStateSense` (provenance hand-made, source Chen et al. 2023): ground speed from the observed position (low-pass
`speed_tau_s` 0.2 s), walking if >= 1 mm/s (hand-set threshold); walk group at `active_hz` while walking, rest group
while not (binary, as Chen: walk ANs follow walking epochs); turn group per side `active_hz * clip(0.5 +- 0.5 tanh(yaw
rate / 1.5 rad/s))` (both sides half-active in straight walking, ipsilateral more in a turn); PE group while
`ctx.extra["proboscis_extended"]` (the body has no such signal yet, so it stays off). Rates are hand-set; no measured rates exist.

Config (off by default; nothing changes unless both keys are present):
```toml
extra_parts = ["fly_reembodiment.ascending:factory"]
[ascending_state]
active_hz = 100.0            # hand-set
groups = ["walk", "rest", "turn"]   # also "pe"
speed_threshold_mm_s = 1.0   # hand-set
speed_tau_s = 0.2
yaw_tau_s = 0.1
yaw_scale_rad_s = 1.5        # hand-set
turn_mirror = false          # control: swap the turn sides
```
Rows in the trace: `an_walking`, `an_speed_mm_s`, `an_yaw_rate_rad_s`, `an_group_hz`.

## Tests (pre-registered, open loop, whole brain, 8 seeds 900-907, loop brain + unedited + shuffled)
Plans and results: `ascending-plans/walk-PLAN.md`, `ascending-plans/compass-PLAN.md`, numbers `ascending-plans/summary.json`,
`trace.json` (copies of `runs/ascending*`, which is not in git). Script `scripts/ascending_test.py`.
- (a) Walking input to DNa01/02, NOT MET. DNa01+02 rate (Hz): base 0, rest group 32.1, walk group 0.02 (0.09 at 400 Hz),
  stand-in 70.8; shuffled connectome 0 / 0 / 0 / 70.5. Walk group: each DNa neuron gets at most 1.6% (DNa01) / 0.5% (DNa02)
  of its input from it, not enough to fire them. Exploratory: the AVLP (rest-matched) group does fire DNa01/02 symmetrically
  (30-33 Hz), through intermediate AVLP and CB neurons. Which state the AVLP route really carries is UNVERIFIED.
- (b) Turn input to the compass, NOT MET. Undriven EPG stayed below 1 Hz in all trials, so no heading shift. Exploratory:
  turn ANs change the PEN_b left-right difference with the side of the turn (right-turn minus left-turn +7.6 and +8.4 Hz
  at two headings); the shuffled control has PEN silent, so it cannot confirm that this is the wiring.
- Where it stops: 1 synapse from the AN groups, only DNa01/02 (and 1,900-6,300 other neurons) are reached; EPG, PEN and
  PFL3 are 2 or more synapses away, and the model's neurons are silent at rest and hold no memory.

## Not done
- Resolve real AN identities: needs Chen et al.'s line-to-FAFB matches or morphology (the paper text read has none) or the FlyWire
  neck catalogue (PMC12222017); then replace the neuropil-name rule.
- A persistent compass in the model (needed before a rotation test is meaningful).
- Closed-loop run with the sense on (the part and its body inputs are checked; whole-brain closed-loop runs not made).
