# FlyWire v783 held-still smell direction and arena replay

Registered 2026-12-07 before the software smoke or full runs. Paths
are relative to the project root (files moved from runs/orchestra/ before any run).

## Question and settings

With the female FlyWire brain, does equal smell add less DNa02 asymmetry than
the archived MaleCNS reference, and does the turn response reverse when the
smell side swaps? Do the four frozen arena stimuli also drive a directional yaw
request under the unchanged amended arena-replay criteria?

Copy the configuration of `runs/hungry-pilot/active-24001/manifest.json`. All
config differences in `runs/flywire-sides/manifest.json` are:

| Key | MaleCNS | FlyWire | Reason |
|---|---|---|---|
| connectome | malecns-v1.0 | flywire-v783 | Select the female graph and its existing runtime bindings. |
| dataset_path | runs/brain-feeding/native-controller-pilot/malecns-v1.0 | ~/.cache/fly-reembodiment/data/flywire-v783 | Use the pinned v783 data in the project's default cache. |
| malecns_mirror_repair | true | absent | MaleCNS-only repair. The female map supplies its own cell IDs and connectivity, including bilateral CB0683. |

The input manifest carries configuration and source path. Historical walking
outputs, environment and completion metadata are omitted. The circuit path,
fast engine, 8 Hz spontaneous ORN drive, measured ORN and antennal lobe,
24 h smell hunger, measured motor decoder and zero wind drive are carried
over. Both maps' measured AL variant excludes positive feedback into ORN,
HRN and TRN receptors. The retained 24 h taste setting is ignored by FlyWire's
runtime. Taste is outside this smell-only protocol. Dataset-specific annotation
and weight bindings change with the map. There is no body, plume, wind input,
food bearing or heading in either part.

## Part 1 — constant input

- One factor per level: antenna exposure. Arms none (0,0), left (c,0),
  right (0,c), both (c,c). Left and right are exact mirrored input layouts.
  Ahead and behind do not exist for direct input. Run c=0.044 and 0.17 as
  separate strata. Each uses seeds 145–160, 16 per arm, 2 s per trial, 20 ms
  windows, no pre-history, 128 scored trials total. Restore the same starting
  brain, ORN adaptation and decoder state each time. Use the established
  `_seed(10000 + seed)` convention. Keep the closed-loop holdout untouched.
- Save all-cell counts and the per-window decoded yaw. Each worker repeats its
  first trial outside scoring and requires exact equality of both saved arrays.
  Bind left/right cells by the pinned FlyWire annotations and confirm turn
  groups agree with the decoder IDs. Record total ORNs per side, their raw
  spikes and spikes per receptor, and the DM1_lPN and VA2_adPN relay counts
  separately per side. Expect similar ORN counts across sides under equal drive.
- Input gate first. For each side, compare ORN counts in its unilateral arm
  and in both against that side in none, and compare its unilateral arm
  against its count in the opposite unilateral arm. All six paired means
  must be positive and greater than their respective sample SD. Report the
  equal-arm left/right spikes per receptor and their paired difference as
  descriptive checks. Relay counts are descriptive because both antennal
  inputs can reach a relay.
- Mean decoded yaw is the mean filtered yaw request in deg/s, positive for
  left. Report absolute and air-relative DNa01, DNa02, their unweighted sum
  (turn), and yaw. The turn criterion uses raw ipsilateral minus contralateral
  turn counts in each unilateral arm. Both means must exceed their own
  sample SD. Report the paired left-only minus right-only L−R contrast,
  which must also exceed its sample SD.
- For each seed, equal-smell lean is DNa02 L−R in both minus DNa02 L−R in
  none. Require absolute mean ≤ 2 SE and strictly smaller absolute mean
  than the archived MaleCNS benchmark. Resolve the brief's approximate
  +3.2 and ~0 to the saved current-default means of +3.3125 (N1, n=16,
  sample SD 1.9225) and +0.5625 (N0, n=16, sample SD 3.7232) from
  `runs/sensor-fix/{N1,N0}/trials.json`. This is a magnitude benchmark
  with historical seeds. A smaller point estimate does not establish a
  between-map effect. The 2 SE gate is a compatibility screen for zero.
- Pass requires input, lean and swap criteria at both levels. A lean
  beyond 2 SE in either direction or no swap after input passes counts
  against the candidate. An input failure blocks interpretation. Report
  each arm and contrast with n, mean and sample SD, and lean SE.

## Part 2 — frozen arena replay

Start after both constant-input workers finish and their records validate.
Reuse `runs/arena-replay/clips.json` unchanged (SHA-256
`c04adb677670c4a26c2793945feb7e4acce840db3ebb8493759713a619adb223`).
Clips 24000, 24001, 24002, 24003 start at 8.88, 3.94, 18.88, 5.06 s
respectively. Reuse the exact stronger-left, stronger-right, equal and air
layouts, seeds 105–112 (8 per clip and arm), 0.20 s air pre-history,
2.00 s scored input, 20 ms grid, all-cell counts, yaw, and one repeat per
worker from `docs/tracks/arena-replay-PLAN.md`. The only experimental
change from the archived replay is map selection and its required bindings.
The existing amended replay scorer must pass at least three of four clips
using its within-side ORN gate, signed yaw shifts versus equal and paired
swap contrast. Report matched-seed summaries with sample SD. The upstream
score checks exact trial coverage, saved arrays and shared worker metadata.

## Smoke and limits

One engineering observation only: seed 144, left-only at 0.044, 0.20 s,
no repeat, one shared-slot acquisition with a 15 minute ceiling. Save the
log and counts. This seed is outside both scored sets.

These assays cannot establish walking or feeding performance, the mechanism
of any improvement, reconstruction completeness, whether an effect is due
to specimen or sex, generalization beyond the clips and doses, or a small
effect below the noise. Frozen clipped replay fixes the sign of contrast
and supplies artificial air pre-history. Absolute air yaw and counts are
reported because a bias present in air can survive baseline subtraction.
The female atlas itself can contain asymmetric recurrent wiring. Before a
scientific success or cause is reported, an independent agent must review
the completed results and plan. Record post-result changes as deviations.

## Amendment 1 (2026-12-07 19:40 PT, after the independent plan review, before any full run)

Reviewed by a separate agent (verdict: OK to run). Changes, made before any scored trial:
- Lean gate: |mean| <= t(15) x SE (2.131 x SE, was 2 SE). "Smaller than the male benchmark" becomes
  descriptive only: at 0.17 the male benchmark (+0.56, SE 0.93) is itself within noise of zero, so a
  symmetric female brain would fail that clause about half the time by chance (rule 7).
- If the direction (swap) gate fails while the DNa01/DNa02 counts are a few spikes per trial (FlyWire has one
  DNa01 and one DNa02 per side), report it as "not readable (too few spikes)" with the yaw series, not as
  evidence against.
- An "INPUT FAILED" level blocks interpretation; it is not a FAIL of the idea, whatever overall_pass prints.
- 29 FlyWire smell receptors have no side label; like the male map's 409, they get no input (not even the
  8 Hz resting rate). Left/right receptors scored: 1114/1132.
- Smoke (seed 144, left only, 0.044, 0.2 s) ran after the move: loads 138,639 cells; ORN L/R 3760/1845;
  DNa02 L/R 4/0; yaw +13.3 deg/s. Engineering check only.

## Result (2026-12-07 21:13 PT; independent review 21:15: result stands, summaries reproduced byte-identical, no setup error found)
Picture: docs/results/2026-12-07-female-map-sides.png. Summaries: runs/flywire-sides/{constant,replay}-summary.json.
- Part 1 FAIL at both levels; input gate passed (smell reaches the intended side). DNa02 spikes in 2 s, mean (SD), n=16:
  - No smell: L 51.25 (2.4), R 32.75 (2.6); yaw +35.2 deg/s. DNa01 symmetric (12.0 vs 11.75). Male map: ~0.2 each.
  - 0.044: left-only L 54.8 / R 1.4; right-only L 40.4 / R 26.6; both L 41.4 / R 0. Lean +22.9 (SE 1.27).
  - 0.17: left-only L 59.1 / R 0.1; right-only L 30.6 / R 16.5; both L 48.3 / R 0. Lean +29.8 (SE 1.38).
  - Right-only smell lowers both turn cells (right halves at 0.17) instead of raising the right one.
- Part 2 (arena replay) FAIL, 0/4 clips: swap contrasts +1.6 to +5.1 deg/s, SD 9-12, n=8.
- Review: sides of DNa01/DNa02/ORNs in the annotations are correct; balance factors not applied; DNa02's direct
  wiring is symmetric (largest inputs PS049 inhibitory 353 L / 378 R; DNa03, DNae005 excitatory). The bias is in
  activity: left DNae005 fires ~51 vs right ~25 spikes per trial with no smell, driving left DNa02 harder. Why is not
  traced (no arm without the 8 Hz receptor resting drive).
- Reading: the female map, set up the same way, has a much larger left lean than the male map (about 10 male SDs at
  0.044), already present without smell. The comparison is historical (different seeds, receptor counts, mirror repair),
  so it does not isolate the map as the cause (rule 1). Switching to the female map would not fix turning.
- Cannot show: why left DNae005/DNa02 fire more; whether the lean is a real female-fly property or reconstruction
  artefact; anything about walking or feeding.
