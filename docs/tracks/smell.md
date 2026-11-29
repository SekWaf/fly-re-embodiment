# Track: smell input and the antennal lobe, 2026-11-28 (research doc step 4, gaps 3 and 4)

Goal: the fly's receptors and first smell station should match real measurements, and the two hand
adjustments that held the lobe down ("cut lobe", receptor output x0.16) should go. Everything below is
opt-in by config keys and off by default (`scripts/loop_parity.py` default scenes stay identical).

## What was built

| Piece | Where | Config keys | Status |
|---|---|---|---|
| Measured receptor input, all 53 receptor types, adaptation with ON and OFF transients | `src/fly_reembodiment/orn.py` (`OrnSense`, `OrnDynamics`) | `orn_model = "measured"`, `orn_spontaneous_hz`, `orn_table`, `orn_k`, `orn_hill`, `orn_lp_tau_s`, `orn_adapt_tau_s`, `orn_adapt_ka`, `orn_sub_gain`, `orn_sub_tau_s` | measured sizes, hand-set dose scale and time constants |
| Receptor response table | `scripts/build_orn_responses.py` -> `configs/circuits/orn_responses_acv_v783.json` | | DoOR merged data (see sources) |
| Gap junctions (electrical coupling) of excitatory local neurons to relay neurons | `brain/antennal_lobe.py` (`gap_junction_pairs`, `gap_junction_strengths`), `brain/fast.py` (`add_gap_junctions`) | `al_gap_total` | mechanism measured, strength hand-set |
| Measured receptor-to-relay short-term depression | `brain/fast.py` (`set_depression`, existing), wired in `foraging.make_brain` | `orn_depression = [u, tau_s]` | measured (Kazama & Wilson 2009) |
| Recorder of brain-wide and lobe rates in the closed loop | `orn.BrainActivityMonitor` | `activity_monitor = true` | measures only |
| Scrambled-connectome control | `foraging.make_brain` | `brain_shuffle_seed` | control |

## Sources (what was read)
Read in full text on PMC through a page summariser (the numbers below are as that summary returned them,
not re-checked against the PDFs):
- Faucher et al. 2013 (PMC3574157), Fig 2D, text: ACV excites ab1A (Or42b, DM1), ab1B (Or92a, VA2) and
  ab2A (Or59b, DM4); acetic acid and ethanol excited no recorded antennal basiconic neuron; ethyl acetate
  strongly excited ab1A and ab2A; acetoin excited ab1B and less ab2A. Spikes/s only in the figure.
- Semmelhack & Wang 2009 (PMC2702439): ACV at 3 ppm activates DM1, DM4, DP1m (strongest), DM2, VA2, VM2;
  treats ACV as a mixture, no components.
- Nagel & Wilson 2011 (PMC3030680): odor-to-LFP filter half-width 105 ms, adaptation reduces amplitude
  and onset slope and gives an overshoot after offset, and outlasts the response by several seconds. No
  adaptation time constant is given in the text.
- Gorur-Shandilya et al. 2017 (PMC5524537): ORN gain falls with the mean stimulus as a power law with
  exponent about -1 (Weber); Hill nonlinearity with n = 1; gain changes within about 130 ms after a variance
  switch, brief pulses act on 500 ms scales.
- PMC3678969 (ab3A response-dynamics paper; authors from memory, Martelli, Ng and Carlson 2013, UNVERIFIED):
  degree of adaptation (peak minus response at 500 ms) / peak about 0.5 for fast odors; integration time
  of the ab3A response about 100 ms; silent periods after stimulus offset.
- DoOR 2.0 (Muench & Galizia 2016, Sci Rep 6:21841), data files only (no paper text read): see Downloads.
Not read: Hallem & Carlson 2006 (only through DoOR), Yaksi & Wilson 2010 (the page was not retrievable
this session; the gap-junction fact is quoted from the project's earlier notes, docs/FOOD_SEEKING.md, and
`brain/antennal_lobe.py`), Kazama & Wilson 2009 (depression numbers from `runs/al-depression/PLAN.md`).

## Downloads
Free public files, about 0.8 MB, into `~/.cache/fly-reembodiment/data/door`: DoOR.data repository
(`ropensci/DoOR.data`, `data/`): `door_response_matrix.csv`, `door_mappings.csv`, `ORs.csv`,
`door_response_matrix_non_normalized.csv`, `door_response_range.csv`, `odor.csv`, and one `<receptor>.csv`
per mapped receptor.

## Result (pre-registered test, `runs/al-measured/PLAN.md`, 6 seeds, judged once)
Main arm = measured receptors + gap junctions (total 4) + remaining feedback x0.3, no cut lobe, receptor x1.
- Relay (projection neurons) graded: no odor 0.9 Hz; concentrations 0.01/0.03/0.1/0.3/1.0 give 9.0/20.1/32.7/39.5/42.0 Hz. PASS.
- FB5AB graded: FAIL. 1.9 Hz at rest, falls to 0 with odor.
- Odor-stop signal in relay (+2.7 to +3.7 Hz) and DNa01: PASS, none in no-odor control; FB5AB none.
- No runaway: open loop max 1.04 Hz, closed loop 4 runs peak 0.41-0.65 Hz. PASS.
- Scrambled connectome: all 0 Hz. PASS.
Verdict: primary NOT met (FB5AB). Legacy arm (cut + x0.16) relay tops at 13 Hz and also fails. Without the gap
junctions or with feedback x0.6 the excitatory local neurons stay active after the odor stops (ignition).
The x0.3 feedback is still a fitted hand number; the default settings keep cut lobe and x0.16.

## Remaining
The gap is not in the antennal lobe inputs we now have measured: whatever excites FB5AB with vinegar lies
downstream (lateral horn / mushroom-body-to-FB pathways) and needs its own measured look.
