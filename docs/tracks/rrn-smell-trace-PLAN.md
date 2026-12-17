# Why smell stops adding to the walking command when Roadrunner rests - held still - PLAN (2026-12-10 09:05 PT, orchestrator draft)

Decision: D-FLY-9 option A (owner "keep going", 2026-12-10 08:49; A is the card default and changes no model default).

## Why
In the Roadrunner (RRN) resting-firing test (docs/tracks/rrn-rest-PLAN.md, Result; 8 seeds, mean Hz per cell over both
sides, 2 s held still) smell and RRN resting firing did not add up:

| RRN rest | smell | RRN | DNg100 | DNg97 | DNa02 |
|---|---|---:|---:|---:|---:|
| off | none | 0.00 | 0.25 | 0.16 | 0.09 |
| off | both | 0.00 | 4.75 | 0.81 | 1.94 |
| 6 Hz | none | 5.78 | 5.91 | 3.22 | 3.34 |
| 6 Hz | both | 5.78 | 5.28 | 1.16 | 1.97 |

(Orchestrator observation from runs/rrn-rest/results/trials, not a test.) ~~RRN's own rate is the same with and without
smell, so smell acts downstream of RRN.~~ (replaced, see Pre-run deviations) The clearest loss is DNg97 (and DNa02): RRN raises it by about 3 Hz without
smell and by about 0.35 Hz with smell. Two candidate mechanisms: (M1) smell recruits inhibitory cells that suppress
RRN's relays or the command cells themselves; (M2) smell removes excitatory drive from RRN's relays (e.g. by inhibiting
them through another route). This plan screens for both, then tests the leading inhibitory candidates by silencing.

## Question
Held still, which cells carry the smell-by-RRN interaction on the walking command (DNg100 + DNg97, both sides), and does
silencing the leading smell-recruited inhibitory cell types remove the interaction?

## Common settings (all stages)
Same brain, manifest and assay as rrn-rest (runs/hungry-pilot/active-24001/manifest.json; runs/rrn-rest/run.py trial
logic): MaleCNS v1.0, odor level 0.17 both antennae for "both", zero odor with manifest spontaneous ORN rate for
"none", 2 s counted from restored state and stimulus onset, RRN resting firing via the existing off-by-default
`resting_firing` option at 0 or 6 Hz on both RRN cells (558868, 525015). Decoder span 25 Hz is hand-set (labelled).
No change to any model default.

## Stage 1 - interaction screen (observation, not a test of cause)
- Arms: RRN {0, 6 Hz} x smell {none, both}. Seeds 61043001-61043016 (16 fresh development seeds). 64 trials.
- Save the full per-cell spike-count vector for every trial (compressed), plus the same per-group summary as rrn-rest.
- Input checks (rule 4) before reading outputs: each RRN cell totals 150-238 spikes over the sixteen 6 Hz/none trials
  (4.69-7.44 Hz, same band as rrn-rest) and 0-15 over the sixteen off/none trials; DM1/VA2 receptor-neuron counts rise
  with smell in >= 14/16 pairs on each side at each RRN level.
- Replication: interaction I = (6b - 6n) - (0b - 0n) on the four-cell command mean, per seed. Reported with n, mean,
  SD, count negative. It "replicates" if negative in >= 12/16 seeds and |mean| > SD. If it does not replicate, stop
  after Stage 1 and report that the rrn-rest finding did not hold on fresh seeds.
- Per-cell effects for every cell (mean, SD over 16 seeds): R = 6n - 0n, S = 0b - 0n, I as above, and
  D = 6b - 6n (smell effect while RRN rests).
- Relays (anatomy, fixed before running): cells on positive-sign 1- or 2-hop paths from either RRN cell to any command
  cell, each edge >= 5 synapses. Report each relay's R, S, D, I.
- Candidate rule (mechanical, fixed before running): an inhibitory cell (FastBrain sign negative: GABA or glutamate) is
  a candidate if it has >= 5 synapses onto a command cell or a relay, and its D is > 0 in >= 13/16 seeds with mean D >
  SD. Score per cell = mean D (Hz) x synapses onto command cells + relays. Sum scores by cell type (all cells of the
  type, both sides; mirrored-missing rule applies to silencing). The top 3 types by summed score go to Stage 2. Ties by
  type name. If no type qualifies, Stage 2 is not run; ~~report M2 evidence (relays with R > 0 and D < 0) instead.~~ (replaced, see Pre-run deviations)

## Stage 2 - silencing test (test of the named candidates)
- Arms: silencing {none, type k for each Stage 1 candidate, at most 3} x RRN {0, 6 Hz} x smell {none, both}.
  Silencing = the existing type-silencing mechanism (zero output from every cell of the type, both sides). Seeds
  61044001-61044012 (12 fresh development seeds). At most 4 x 4 x 12 = 192 trials.
- Input checks: as Stage 1 scaled to 12 seeds (RRN 6 Hz/none per cell 113-178 spikes, off/none 0-11; DM1/VA2 smell rise
  in >= 10/12 pairs each side in every silencing arm); every silenced cell 0 spikes in every trial.
- Measure: per seed, I on the four-cell command mean in each silencing arm; reduction Delta_k = I_k - I_none.
- Baseline must replicate: I_none negative in >= 9/12 seeds and |mean| > SD; otherwise INVALID for causal reading.
- Pass rule for candidate k: Delta_k > 0 in >= 10/12 seeds, mean Delta_k > its paired SD, and mean Delta_k >= 50% of
  |mean I_none|. ~~A pass names type k as carrying at least half of the interaction in this model.~~ (replaced, see Pre-run deviations)
- ~~Counts against M1: no candidate passes.~~ (replaced, see Pre-run deviations) Non-specific warning: if silencing k also removes the smell effect at RRN off
  (S_k <= 0 in >= 9/12 seeds) or drives the command cells above 20 Hz without smell, report it as a broad
  disinhibition, ~~not a specific interaction carrier.~~ (replaced, see Pre-run deviations)
- Descriptive: DNg100 and DNg97 separately, per side; DNa02; decoded drive (hand-set span).

## What it cannot show
Held still, no body: no walking speed, no steering. Silencing is a model manipulation; ~~a pass shows what carries the
interaction in this connectome model, not that a real fly's smell suppresses walking the same way~~ (replaced, see Pre-run deviations) (real DNg100/DNg97
rates are UNVERIFIED; RRN rest was measured in females, the model is male). Development seeds only; held-out seeds are
untouched. Does not decide the speed decoder span (owner's call) or whether resting firing should be on by default.

## Implementation (builder)
Extend runs/rrn-rest/run.py logic into runs/rrn-smell-trace/ (run.py, score.py, queue.sh, anatomy.py for the relay
and candidate lists); keep rrn-rest files unchanged. Stage 2 candidate list is written by score.py stage1 to
runs/rrn-smell-trace/results/stage1/candidates.json and read by queue stage2; nothing hand-edited between stages.
Freeze with SHA-256 pins after review.

## Builder notes

The pinned MaleCNS v1.0 graph has 23 distinct intermediate relays and zero qualifying direct paths at the 5-synapse floor. The table ranks relays by the strongest bottleneck across their qualifying paths. The anatomy JSON records every qualifying path and both edge counts.

| Relay type | Side | Body ID | Strongest path's smaller edge |
|---|---|---:|---:|
| VES088 | right | 11413 | 83 |
| VES088 | left | 12988 | 53 |
| GNG104 | left | 10103 | 52 |
| GNG587 | left | 11920 | 45 |
| CL311 | left | 10487 | 25 |
| CL264 | left | 11813 | 22 |

The anatomy includes 1,030 inhibitory inputs, with 581 GABA, 448 glutamate and 1 histamine. An input qualifies through a single edge of five or more synapses. Its ranking weight sums all synapses onto the distinct command and relay targets, including smaller edges. The histamine cell is recorded under the FastBrain sign map. The registered candidate rule uses GABA and glutamate. Seventeen inhibitory cells lack native type labels. The scorer reports any that meet the firing criterion as untyped hits because the existing type-silencing assay requires a native type name.

| Input type | Side | Body ID | Transmitter | Synapses onto command cells and relays |
|---|---|---:|---|---:|
| VES045 | left | 11061 | GABA | 2,130 |
| VES045 | right | 11363 | GABA | 1,911 |
| GNG458 | left | 520884 | GABA | 1,854 |
| GNG458 | right | 26344 | GABA | 1,758 |
| SMP543 | left | 10963 | GABA | 1,427 |
| GNG581 | right | 12612 | GABA | 1,401 |
| SMP543 | right | 10798 | GABA | 1,311 |
| AN02A002 | right | 10180 | glutamate | 1,302 |
| GNG581 | left | 513473 | GABA | 1,249 |
| AN02A002 | left | 10671 | glutamate | 1,241 |

- The anatomy uses raw signed counts before simulation weight changes or mirrored wiring. The simulation uses the predecessor's manifest and trial loop. Type silencing uses native IDs from the actual simulation, includes configured mirrored copies and cells of unknown side, and reports when only one anatomical side is represented.
- The scorer pools DM1/VA2 receptor neurons by side as in the predecessor and uses sample SD. Stage 1 writes per-cell mean and sample SD vectors to `per-cell-effects.npz` in the order in `results/cells.json`. The score points to the archive. `candidates.json` carries the ranked `candidates` list, replication status and M2 relay report. Stage 2 starts only on replication with a nonempty list.
- The Stage 2 20 Hz warning uses the across-seed four-cell mean in either no-smell arm. The numeric verdict follows the registered Delta rule. ~~A flagged type is described as broad disinhibition and excluded from the specific-carrier list.~~ (replaced, see Pre-run deviations)
- Seed 211 was an engineering observation from one 2 s window at 6 Hz with bilateral smell. At startup, usable physical and commit memory headroom was 41.23 GiB. Brain setup took 23.19 s and the trial took 13.68 s (13.70 s with the output save). The 166,701-entry `int32` vector held 274,217 spikes. All 28 group-by-side sums matched the JSON, including both odor groups. This observation cannot establish replication or a circuit mechanism.
- No deviations from the registered seeds or numeric pass rules. The registered trials are pending independent pre-run review and launch by the orchestrator.

## Pre-run deviations (decided by independent reviewer AC, 2026-12-10)

> PASS means whole-type silencing shifted the signed four-cell interaction upward by at least half the baseline magnitude. Report paired changes in D and S separately, and flag sign reversal.

> Rename `specific_interaction_carriers` to `numeric_passes_without_registered_warnings`. Replace “counts against M1” with “none of the screened types met the intervention criterion.” Treat M2 relay signs as descriptive.

> RRN’s two-second mean was unchanged; spike timing and pathway location remain unresolved.

> In `check_inputs`, require `differences.mean() > differences.std(ddof=1)` alongside the registered odor sign count. Report DM1 and VA2 separately by side, RRN counts in both odor conditions, and their matched changes under silencing. A receptor gate cannot localize the effect to a candidate’s command-facing synapses.

> In `stage2_outputs`, compute `I_none`, `I_k` and `Delta_k` separately for each command ID using the existing contrasts. Report each paired mean, sample SD and n alongside the four-cell result. Keep the pooled threshold. Attribute findings to the four-cell mean unless the cell-level results support a wider claim.

> After scoring, an independent reviewer must check the frozen plan and results before any causal or success claim reaches the owner.

## SHA-256 pins

Hashes cover raw bytes. The plan hash includes the blank line before this heading.

- `ec8885185e0d39d6e17fbe3f67279ce2b8899775fc1f9e8552b30d4560c98b1f`  `docs/tracks/rrn-smell-trace-PLAN.md (bytes before the SHA-256 pins heading)`
- `66e34cc9ad3cbfa488048b3200efe29d64b4ce264e23238537c9208afa5931fb`  `runs/rrn-smell-trace/anatomy.py`
- `2d6048627286554694cdbec86ef1a6da92677cebd37cca82e63d1020786a99eb`  `runs/rrn-smell-trace/run.py`
- `48c951d9b3b28658118b3e5b06b9f06061b2b550daec8dad0353d8bbb801cde9`  `runs/rrn-smell-trace/score.py`
- `e2d3cb611105c17a675ae17ecf904deaab8b4d359c66fd67b4db7d2bf62c37bb`  `runs/rrn-smell-trace/queue.sh`
- `8f2960d38c78373d3a2dd0dc2ff35627f81ecc191ffe5e89671dc221e5f851ce`  `runs/rrn-smell-trace/results/anatomy.json`
- `db55dd63d458cad4b7f21233d6fcf9fba57fceb47ffdf67ed6c7f59ea104b100`  `runs/rrn-smell-trace/fixtures/test_score.py`

## Result (2026-12-10 10:20 PT; independent review (helper AE, Astra 6.2 high): scores correct, all 256 trials recomputed, pins match)

Run 2026-12-10 09:18-09:56, `bash runs/rrn-smell-trace/queue.sh`: Stage 1 PASS (replicated, 64 trials), Stage 2 FAIL (192 trials).

**The interaction replicated. None of the screened types met the intervention criterion.** With the model held still, smell added less to the four-cell walking command when Roadrunner (RRN) resting firing was on. The unsilenced interaction was −4.56±2.40 Hz in Stage 1 (negative in 16/16 seeds) and −4.01±1.66 Hz in Stage 2 (12/12). Values are means ± sample SD across matched development seeds.

RRN passed its input checks. Smell increased both DM1 and VA2 receptor counts on each side in every pair. Silencing left matched RRN and receptor counts identical. Every targeted cell emitted zero spikes. In screen rank order, GNG011 comprises two central-brain neurons, DNge046 four descending neurons, and DNge129 two descending neurons. All are bilateral GABA types in the model.

At Stage 2 baseline, smell changed the command by +2.91±0.76 Hz with RRN off (S) and −1.10±1.46 Hz with RRN resting (D). Both tables use Hz and n=12. The interaction I is D−S. Changes are paired against baseline.

| Type silenced | I | Change in S | Change in D | Change in I | I increased |
|---|---:|---:|---:|---:|---:|
| GNG011 | −4.12±1.95 | −0.32±1.57 | −0.44±2.43 | −0.11±3.15 | 7/12 |
| DNge046 | −4.59±1.71 | −0.02±1.21 | −0.60±1.95 | −0.58±2.24 | 5/12 |
| DNge129 | −3.11±1.20 | −0.44±1.22 | +0.46±2.12 | +0.90±2.26 | 8/12 |

| Command cell | Baseline I | GNG011 I / change | DNge046 I / change | DNge129 I / change |
|---|---:|---:|---:|---:|
| DNg100 left | −5.71±2.95 | −5.67±3.02 / +0.04±4.56 | −6.54±2.29 / −0.83±3.53 | −4.21±1.80 / +1.50±3.66 |
| DNg100 right | −4.92±2.46 | −4.96±2.63 / −0.04±4.26 | −5.54±2.35 / −0.62±3.05 | −4.08±1.89 / +0.83±3.48 |
| DNg97 left | −2.54±1.45 | −2.67±0.89 / −0.12±2.19 | −3.00±1.09 / −0.46±1.79 | −2.08±1.00 / +0.46±2.04 |
| DNg97 right | −2.88±1.05 | −3.21±1.74 / −0.33±2.44 | −3.29±1.78 / −0.42±2.04 | −2.08±1.28 / +0.79±1.86 |

No pooled shift reached half the baseline magnitude, exceeded its paired SD, or was positive in 10/12 seeds. No mean interaction reversed sign or triggered a broad-disinhibition warning. Smaller or combined contributions remain possible. This held-still assay cannot locate the responsible synapses, resolve spike timing, or establish walking, steering, or a mechanism in living flies.


## Post-result observation (orchestrator, NOT a test; not reviewed against the plan)
`runs/rrn-smell-trace/obs_input_split.py` (results/obs_input_split.json) splits each command cell's and relay's
synapse-weighted input change from smell into presynaptic types, using Stage 1 spike vectors. Smell recruits large
inhibition onto every command cell and relay from many GABA types at once (onto DNg100: DNge129, GNG127, AN00A006,
AN05B007; onto DNg97: GNG127, AOTU019, AN00A006, DNge046), both with Roadrunner off and resting; no single type
dominates. This is consistent with the Stage 2 outcome (no single silenced type moved the interaction) but does not
show which combination, or which non-linear property of the model cells, produces it.
