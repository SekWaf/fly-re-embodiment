# Closed-loop leg sensing development pilot

Does the fly with leg feedback and smell pass the steering pilot's input, yaw and progress rules against matched controls? Use the entire design and thresholds in `steer-pilot-PLAN.md`, including its limits on causal and generalization claims. This is a development pilot. A matched legs-on versus legs-off contrast can screen for a closed-loop effect. A causal account of the neural pathway requires a separate held-still assay.

- Arms in scorer order are `legs_on_active`, `legs_on_blind`, `legs_off_active`. The first control changes only odor availability and leaves spontaneous odor receptor activity intact. The second changes only leg feedback. All arms keep neural yaw connected. The original no-yaw command audit still applies to the original pilot.
- Each arm uses seeds 24204, 24205, 24206 and 24207, with food left (+90°), right (−90°), ahead (0°) and behind (180°) at 12 mm in the initial body frame. All 48 trials use 8 s, 20 ms coupling, the pilot's native settings, and its warm-started canonical plume transformed with its original reflection, rotations and translation. Wind input stays off.
- Apply the original completeness, settings, pose and plume audits. Apply the odor and leg gates below. Report afferent class and DNa02, AN03A008 and AN04B003 spikes by side in addition to the existing columns. Yaw applies to `legs_on_active`. Both progress contrasts use `legs_on_active` minus the corresponding control. Missing or invalid traces give INVALID. A failed input gate, yaw of the same sign at both lateral bearings, or a progress contrast no larger than its paired SD counts against a pass. Report four matched seed values and spread for each aggregate. Keep reserved final-test seeds untouched.
- Prepare only. The queue permits up to three workers, at least 120 s between slot starts and at least 16 GiB available at each slot acquisition. Review the plan and any eventual saved results independently before making a causal or success claim.

## Engineering checks before a scored run

- Compare live-supplied samples and replay of the same recorded body windows through the frozen encoder. Compare rates and carried direction/contact state, check the named geometric angle and rate against the existing body recorder, and check that the first sample has no preceding contact history.
- Use the pilot's left layout and seed 24204 for three headless 0.2 s smoke cases. Hold full runtime settings fixed and vary only option serialization (missing, explicit false, true). Require identical complete `trace.jsonl` bytes between missing and false, with 10 rows in each case. Record bilateral afferent and turn-cell counts for the single true case. Check at least 18 GiB available before each case and use shared brain slots. These single-seed engineering checks cannot establish a causal or behavioral effect.

## Orchestrator additions (2026-12-08 21:46 PT, before review and before any scored trial)
- Context: held-still replay (docs/tracks/leg-senses-PLAN.md Result) raised DNa02 to ~29 Hz from leg feedback, driven
  almost entirely by the front-leg touch input, which is sensitive to its borrowed strength (leg-touch-sweep Result); the
  same replay leaned left (+27 deg/s). The scale stays frozen at the borrowed value (no tuning).
- Expectation stated in advance: the left lean may make the legs-on fly circle left regardless of food side; that outcome
  is "yaw of the same sign at both lateral bearings" and counts against.
- Descriptive (no verdict): DNa02 left/right Hz while walking in each arm against the real walking benchmark (median 19.9,
  range 6.1-26.3 Hz); path pictures for all 48 trials; walking speed.
- Cannot show (adds): whether the real fly's turn-cell walking firing comes from touch; behaviour at other touch strengths.

## Plan review (2026-12-08 21:47 PT, independent agent Astra 6.2 high, before any scored run)
Verdict: don't run until fixed. Fix first: (1) leg-input delivery becomes a prerequisite for scoring movement: a frozen
acceptance rule per afferent class and side in both legs-on arms tied to the encoded body input (not "all classes increase",
since claw did not in the replay), zero encoder drive in legs-off (background spikes allowed), fixtures for silent and
side-swapped inputs; a failed gate makes behaviour unreadable. (2) Odour contrast uses legs_on_active - legs_on_blind;
odour delivery in legs_off_active verified directly from exposure and receptor activity. (3) The scored off path must equal
a matched pre-change trace in all original fields (only declared telemetry additions removed). Optional: pin plan, runner
and scorer hashes before launch; define "while walking" and its time denominator before comparing DNa02 with recordings.

## Leg input gate

- For each 20 ms input window, log `leg_input.samples` from the six legs immediately before the brain step, with angle (degrees), signed rate (degrees/s) and prior-window front tarsus contact. Recompute drive independently in the scorer from those samples and the frozen encoder and MaleCNS bindings. Start each trial with empty history and require no contact in the first sample. Check each class and side against `leg_input.drive_hz`, the summed input rates actually passed to the brain for the mapped cells in that window. Missing or invalid telemetry gives INVALID.
- In each legs-on arm, at every bearing, for each seed and side, require positive trial-total expected drive for hook, club and touch. For each of those classes and each side, the actual trial spike total must strictly exceed the same-seed, same-bearing `legs_off_active` total in at least three of the four seeds. Report the expected drive and matched spike differences with their seed values and spread. Claw drive is audited and its counts and differences reported. Claw recruitment and positive claw drive have no threshold.
- The `legs_on_blind` versus `legs_off_active` spike check is an operational recruitment threshold. Its arms also differ in odor availability, so its spike excess supports no causal claim about leg feedback.
- In `legs_off_active` require zero drive for every mapped class and side in every window, including claw. The off arm logs null samples because body sampling is disabled. Afferent background spikes are allowed.
- Failed delivery gates give FAIL with behavior unreadable and withhold yaw and progress verdicts. Descriptive movement and input summaries remain available for complete traces. Use no-brain fixtures for a pass, silent encoder, silent afferents, side-swapped samples and spikes, nonzero off drive, and missing telemetry.

## Odor input gate

- At each lateral bearing and on each antenna, compare `legs_on_active` with `legs_on_blind`: active mean exposure must be positive and the mean matched DM1 excess must exceed its sample SD across the four seeds. Blind exposure is zero in every window.
- In `legs_off_active`, at each lateral bearing require positive exposure and positive DM1 spikes in exposed windows on each antenna in every seed. Report exposure, ORN and DM1 totals, and DM1 spikes in positive-exposure windows. This documents coincident exposure and receptor activity in that arm. The matched odor effect is estimated in the legs-on arms.

## DNa02 while walking

- A walking window has mean horizontal thorax speed strictly greater than 1 mm/s, computed as the distance between the previous and current positions divided by 0.020 s. Use the initial thorax position for the first window. Divide each side's DNa02 spikes in those same windows by the number of walking windows times 0.020 s, in Hz. Report walking time and speed and each seed's rates and spread by arm and bearing. For zero walking time, leave the rates undefined and report how many seeds contributed. The comparison to the recording benchmark is descriptive.

## Scored off-path equivalence

- For seed 24204, left layout, 0.2 s, use identical scored legs-off runtime settings under the current working source and the committed source at `8bdfaba` (also `HEAD` when reviewed). Use the same runner and the pre-change instrumentation for the baseline. Require ten rows and byte equality of the original rows after dropping the declared `leg_spikes` and `leg_input` fields from the current trace. Filter monitor-only readout IDs from legacy `spike_counts` and `rates_hz` in the scored off runner, preserving native and originally recorded values. The equivalence check covers one seed, layout and duration.

## SHA-256 pins

The plan digest covers the exact bytes before the `\n## SHA-256 pins\n` delimiter. Code digests cover complete files.

- Plan body `1e831cc80061b72226b297938bfdb293cc3d9146cd2c467a705ab7fb8e91e260`
- `runs/leg-loop/run.py` `4858ebf9748169d93dada4305b1cfe72d2015e12b25e5a0905adaf74aaa7fa94`
- `scripts/steer_pilot_run.py` `57676aa9cc5a806a10a860811a32aa1a064940e0ba8b25198ae5abd5dc485066`
- `runs/leg-loop/score.py` `d70d0a64a5b38d3929edef2273ac225a737f32de8c10b20804965d5d3263d0ed`
- `scripts/steer_pilot_score.py` `abdfc6cfb3d48e92485f42c1285d1b6d2c3bba67652960d43e649ef317d00783`

## Result (2026-12-10 02:50 PT; independent review 02:47 (helper U, Astra 6.2 high): FAIL stands, re-score identical from all 48 traces, wording fix applied)

Run 2026-12-09 22:41 to 2026-12-10 02:23, `bash runs/leg-loop/queue.sh`, 48 trials (3 arms x 4 bearings x seeds
24204-24207), frozen scorer `runs/leg-loop/score.py` -> `runs/leg-loop/results/score.json`. All input gates passed
(odor, DM1, and leg-afferent delivery with zero drive mismatch windows).

Verdict (registered rule): **FAIL**.
- Yaw: food left +3.86 deg (SD 8.50, n 4), food right +7.94 deg (SD 7.92, n 4). Same sign at both lateral bearings,
  which counts against (rule line 20).
- Progress contrasts (legs_on_active minus control, per seed): vs legs_on_blind -0.18 mm (SD 0.46), vs legs_off_active
  -0.05 mm (SD 0.37). Neither exceeds its SD.
- Descriptive: with smell present, DNa02 bearing means while walking were 2.4-3.3 Hz left and 1.4-1.7 right with legs
  on, and 2.0-3.1 left and 1.3-2.0 right with legs off. Legs-on smelling flies walked 3.14-3.46 of 8 s at 1.59-1.65 mm/s
  during walking windows. Blind legs-on flies walked 0.75 s (SD 0.49). Each bearing has four seeds. `score.json` gives
  individual values and sample SDs. The 19.9 Hz recording median used a different walking criterion.

Why the leg sense added nothing here. Observation, not a test (helper T, runs/orchestra/r6/answer-T-footcontact.md,
docs/tracks/foot-contact-PLAN.md). All 32 legs-on trials registered one onset of encoded touch input per front foot
after startup. Summed left/right drive was 63,450/49,950 Hz-windows. In the first 3 s of seed 24204, active-right,
replayed thorax positions matched exactly. Raw contact occupied 98.31%/98.24% of substeps. Gaps lasted at most 0.5 ms,
so every 20 ms window contained contact. The sampler agreed with those windows in all three replay arms. Full drive
produced 35/33 subsequent binned touchdowns. Weak drive is a plausible explanation. Other trajectories, contact
mechanics, touch strengths and the cause of the steering failure remain unresolved.

What this does not show: whether leg sensing would steer a fly that walks at real speed; it cannot separate gait from
plume effects; development seeds only. Whether a real fly's front feet unload at ~1 mm/s is UNVERIFIED (DeAngelis et
al. 2019: slower walking mainly lengthens stance).
