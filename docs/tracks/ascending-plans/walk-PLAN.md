# Pre-registration: do walking-state ascending neurons reach DNa01/DNa02? (2026-11-28)

Written BEFORE any run of scripts/ascending_test.py. Rules are fixed; a new idea = new plan, new seeds.

## Question
Can the AN input of `src/fly_reembodiment/ascending.py` (the body walking -> AN groups) replace the hand-set
WalkingStateDrive (400 Hz x 2 mV on DNa01/DNa02)? Open loop, whole brain, fast engine, 1.5 s per trial.

## Matching (low confidence, by neuropil name; Chen et al. 2023 gives no FlyWire IDs)
walk = cell_sub_class AN_GNG (653); rest = AN_AVLP (189); turn = names containing WED (24); pe = names with PRW (17).
Rates: 100 Hz while active (hand-set; Chen et al. report calcium imaging only, no rates). Sensitivity arm 400 Hz (reported, not judged).

## Trials per seed (seeds 900-907, brain reset to the seed each trial)
base (no input) | rest (rest group 100 Hz) | walk (walk group 100 Hz) | walk400 (walk group 400 Hz, sensitivity) |
standin (DNa01+DNa02, 4 neurons, 400 Hz at 2 mV weight: the existing stand-in, no AN input).
Brains: `loop` = the loop's brain (configs/food_brain.toml + feed_closed_test settings: balance, one-sided edges removed,
antennal lobe cut, receptor factor 0.16, ipsi boost 1.4); `source` = unedited FastBrain; `shuffled` = unedited FastBrain with
shuffled connectivity (shuffled_seed 1; control).
Measure: DN = mean firing rate (Hz) over the 4 DNa01/DNa02 neurons across the 1.5 s trial.

## Pass rules (all on the `loop` brain unless stated)
- A1: DN(walk) - DN(rest) >= 5 Hz in at least 7 of 8 seeds.
- A2: median over seeds of DN(walk) - DN(base) >= 0.5 x median of DN(standin) - DN(base). (The real input can stand in.)
- A3: shuffled-connectome control: median over seeds of DN(walk) - DN(rest) is below half the `loop` median, and the `loop`
  median is >= 5 Hz (so the control means something).
- Verdict A = MET only if A1, A2 and A3 all hold. Otherwise NOT MET, and the failure is traced: per-stage rates
  (ANs -> their postsynaptic types -> DNa01/02) from the saved all-neuron counts and the linear input-fraction path
  (scripts/ascending_test.py trace).

## Not judged
walk400, the `source` brain, which walk-set definition is right.

## Result (run 2026-11-28, seeds 900-907; all 8 seeds x 3 brains finished; `runs/ascending/summary.json`)
Verdict A: NOT MET (A1, A2 and A3 all fail).
- DN rate, mean over seeds (Hz), `loop` brain: base 0.0 | rest 32.1 | walk 0.02 | walk400 0.09 | standin 70.8.
  `source` brain: identical numbers. `shuffled`: base 0, rest 0, walk 0, standin 70.5.
- A1: walk - rest was about -32 Hz (negative in all 8 seeds, -30.2 to -36.0): fails (needed >= +5 in 7 of 8).
- A2: walk - base median 0.0 Hz against 0.5 x 70.8 = 35 Hz: fails. The walk group cannot stand in.
- A3: needs the loop median >= 5 Hz; it is -32; fails (the shuffled control is 0 everywhere).
Trace (scripts/ascending_test.py trace, `runs/ascending/trace.json`):
- Walk group (AN_GNG, 653 neurons driven at 99 Hz): it reaches 6,344 neurons in one step, but its largest share of any DNa01/02 neuron's input is 1.6% (DNa01) and 0.5% (DNa02);
  DNa01/02 stay at 0.0 Hz, also at 400 Hz. The model's DNa neurons need about 7 mV of summed input and are silent, as nav.md found for other weak pathways.
- Rest group (AN_AVLP, 189 neurons) DOES drive DNa01 and DNa02 (29.7-33.4 Hz each, left and right equal), through 2-3 synapses (largest direct share only 0.09%, so
  by intermediate AVLP/CB types that fire 100+ Hz).
  EXPLORATORY, found after seeing the results: the AVLP group drives the steering neurons and the GNG group does not. Chen et al. say the AVLP is told about both resting and walking, and the
  AVLP set also holds puff neurons, so which state this route really carries is UNVERIFIED; it is the opposite of what A1 assumed.
