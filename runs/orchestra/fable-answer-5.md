**Advisor answer 5** (read-only; shell was denied, so nothing below is computed — each check is for you to run)

## 1. Is "threshold loop + weaker entry" the most likely reading?
- **Plausible, not yet the leading one.** Three other readings fit the same numbers, and the trace method cannot see two of them.
- **One-sided resting state.** Right PS196_a at wind off already spans 4–56 spikes, overlapping the "on" range 39–67 (`mirror-loop-trace.md:21`). The loop may be half-on on one side before any wind, so "switches on 12/12" lacks a clean definition.
- **Tonic inputs are invisible.** The trace scores weight × (arm − off) (`mirror_backtrace.py:41, 50`). A sender firing the same with and without wind scores zero, though it sets the distance to threshold.
- **Outside senders that fire differently are filtered out.** The entry table keeps only senders firing alike within 30% (`mirror_backtrace.py:107`). AMMC030 (23 vs 84), AMMC033, GNG579 and DNge045 respond more on the mirrored side (`fable-answer-4.md:7`). If any inhibit loop cells, they would explain why PS059 drops on both sides (`walkmode-mirror-PLAN.md:88`), which a merely unlit loop does not.
- **Compounded loop gain.** Links "within 10–30%" (`mirror-loop-trace.md:18`) multiply around a loop: four links at 0.8 give 0.4. Entry weight may be a minor part.
- **Kept same-side partners (0.7%) are unlikely.** AMMC012 fires alike on both sides, and 109 vs 62 is native wiring, not a mirror-rule product.
- **Cheapest checks, no simulation:**
  - Wind-off spikes per loop cell, per side, per seed, in all three saved runs (groups, mirror, silence); look for two clusters across seeds.
  - Largest eigenvalue of the loop's weight block versus its mirror image.
  - Entry table with the fire-alike filter removed, loop members excluded, signs shown.
  - Cell counts and total input per side for AMMC012, PS234 and PS261.

## 2. Direction
- **The sign matches.** The encoder gives wind from the right as C_right + E_left (`senses.py:238-240, 274-277`), and the brain turns right, toward the wind.
- **Real flies:** hungry walking flies turn upwind at attractive-odour onset, need their antennae for it, and drift slightly downwind without odour (Álvarez-Salvado et al. 2018; Steck et al. 2012 — UNVERIFIED).
- **"Behaving correctly" is too strong.** With PS059 silenced the same input turns the brain +83 the other way, so the sign is a balance of two large opposing paths.
- **The reflex route is doubtful.** Real upwind turning is thought to compare the two antennae and pass through the central complex (Suver 2019; Okubo 2020; Matheson 2022 — UNVERIFIED), not a direct antenna-to-turn-cell route.
- **Front wind should not turn the fly.** Here it gives −15.7 (`walkmode-mirror-PLAN.md:80`), so the bias is central, not only a missing right path.
- **Not tested: smell gating.** No arm had wind without smell under walking mode. Without it this is a wind reflex, not smell-driven upwind turning.

## 3. Is the loop known?
- **I know no functional study of PS047, PS196, PS099, PS234, PS261 or PS059 by name** — UNVERIFIED. The posterior slope is a premotor region feeding steering and neck descending cells (Namiki 2018 — UNVERIFIED).
- **Parts of the web look like the known wind pathway.** LAL138 is, I believe, the WL-L cell that carries wind direction to the compass, and WEDPN cells are wedge wind relays (Okubo 2020; Suver 2019 — UNVERIFIED).
- **The left-only cluster includes GLNO and ExR4** (`fable-answer-4.md:5`), central-complex inputs where airflow signals are reported (Currier 2020 — UNVERIFIED).
- **Female cross-check:** match by the hemibrain-type column or by connection pattern, since names failed (`mirror-loop-trace.md:35`).

## 4. Next 4 hours and owner decisions
- **First 30 minutes:** the four no-simulation checks in section 1.
- **Then one registered held-still test, seeds reused and paired:**
  - Arms: off, E_left, mirrored E_right, each with native wiring and with the AMMC012 crossing weights onto PS234/PS261 swapped left-for-right (diagnostic only, never the model).
  - Add mirrored E_right at ×1.4 and ×2 input.
  - Primary measure: PS196_a spikes per side. Yaw is secondary, because higher gain floor-limits the turn cells (`walkmode-mirror-PLAN.md:29`).
- **Counts for the idea:** the swap moves ignition to the other side, and the right ignites near ×1.4 and turns left.
- **Counts against:** no ignition at ×2, or ignition with no left turn (then downstream is lopsided too).
- **Add a 1 s wind pulse arm.** If the loop stays on after wind stops, it latches. The model has no fatigue to stop that, which would make the root cause the model's all-or-none amplification of small left/right differences, not the antenna.
- **For the owner, in plain words:**
  - Mirroring the antenna did not help; the lopsidedness sits in the brain's own wiring or resting state. Recommend closing D-FLY-6 option A.
  - Choose: accept one-sided wind; average left and right wiring across the whole brain by one stated rule (a big invention); or first check the female map.
  - D-FLY-5 is still the gate for everything about wind.

## 5. What is being done wrong
- **The silencing Result is missing from the plan file.** `walkmode-silence-PLAN.md` ends at the plan review (`:51-54`), while `STATUS.md:3` points there for the Result.
- **Walking back through a recurrent loop by greedy largest gap cannot find an origin** (`mirror_backtrace.py:79-85`): every loop member differs because the others do. Only the entry table bears on cause, with the blind spots above.
- **The trace uses the unreadable mirror run, seeds 157–168; the silencing used 145–156 with no mirror.** Confirm the loop ignites under E_left in the silence and groups counts too.
- **"12/12 vs 0/12" has no registered on/off criterion.** Define it per seed, as paired change from wind off, before the next run.
- **The silencing showed a hidden opposite path four times larger than the net turn.** Trace what excites left DNa02 once PS059 is off, before calling anything the wind path.
- **PS059 is active at rest.** Silencing it lifts wind-off left DNa02 from 18.7 to 24.5 Hz, which supports checking the resting state first.