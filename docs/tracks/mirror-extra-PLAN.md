# Extra MaleCNS mirrors diagnostic

Writeup before connectivity inspection or held-still execution. No live brain work during preparation.

## Anatomical eligibility

For AN05B007 and AVLP030, inspect the full pinned MaleCNS v1.0 annotations and unsigned synapse counts. Search the opposite side, using soma side first and root side second, and report unknown-side matches separately. Keep untyped and differently typed bodies. Compare directional, synapse-weighted vectors keyed by partner type and partner side, flipping the template side labels. Use annotated atlas group for partners without a type where available and omit unidentified partner types from the cosine, while reporting the total edge weights. Check incoming and outgoing cosine and coverage separately so a tiny fragment or one large partner cannot establish identity. Also inspect cross-annotation and group labels. For FlyWire v783, use the matched annotation type and the same directional profiles. An ambiguous partial or differently typed match triggers an unclear verdict unless identity can be resolved independently. A missing verdict means no plausible twin in this release, with untraced tissue and poorly annotated fragments unresolved.

## Held-still protocol

Eligible additions only. If neither is eligible, the queue must fail before starting a brain. If both are eligible, this first test treats the extra mirrors together as one intervention and cannot attribute an effect to either cell alone.

Use the smell-only configuration from `runs/hungry-pilot/active-24001/manifest.json` with current defaults, including CB0683 and the humidity/heat sensor fix. Same warm start within each topology, same reset protocol and input time course. Compare extra mirror off and on with `--save-all`, 2 s, held-out seeds 129–144, 16 matched pairs at each level 0.17 and 0.044. Antenna stimulus tuples are none (0,0), left (level,0), right (0,level), and both (level,level). Left and right are matched mirror controls. Direct antenna stimulation uses no arena or spatial starting target, so ahead and behind layouts do not apply. Repeat the first trial in each process and require identical replicate counts.

## Input gate and scoring

Before considering outputs, require a positive mean receptor increase over none on each stimulated side, including both sides in the both arm. In each one-sided arm require a larger evoked receptor increase on the stimulated antenna than the opposite one. For each level, arm and antenna, the on mean ORN count must stay within 2% of off. Report mean and sample SD across seeds, with n, for those checks, DNa01 and DNa02 by side, each candidate body and its mirror if added, and mean decoded yaw request over each trial using the manifest steering readout.

At each level calculate per-seed DNa02 evoked lean as (left minus right) in both minus the same value in none. The improvement is absolute off mean minus absolute on mean. Require improvement greater than both 2 Welch SE (using sample SDs of the two arms' per-seed leans) and the larger lean SD, as required by the project noise rule. For one-sided responses subtract the side-specific none counts, then compare the left-only DNa02 (ipsi, contra) means to the right-only (ipsi, contra) means. The sum of absolute discrepancies must decrease. In the on arm the ipsilateral-minus-contralateral mean must exceed its sample SD for each mirrored stimulus. Require the symmetry gain to exceed the larger across-seed SD of the within-seed sum of absolute discrepancies. For each of both, left and right, require on mean total DNa01+DNa02 activity at least half off and a positive off total. Both levels must pass. No change beyond the noise, absent side swap, or collapse below 50% counts against the intervention. A failed input or replicate gate invalidates the comparison.

## Limits and review

This compares a synthetic mirror with the current model. It cannot identify real synaptic counts, rule out other missing cells, or establish a walking turn. Do not infer a cause or report success until an independent agent reviews this plan and the results. Arena replay is deferred. The existing four-clip replay uses full MaleCNS stepping and would extend the two-process queue.

## Static anatomy eligibility

The exact counts below come from the pinned unsigned graph. All 211,577 MaleCNS annotation rows were searched. Each pair of cosine values is input/output. Candidates are ranked by the geometric mean of these two values. Totals include all raw edges, including partners whose identity did not enter the cosine. See [full ranked profiles](../../runs/mirror-extra/anatomy.json).

| Cell and MaleCNS verdict | Best opposite untyped | Best opposite different type | FlyWire mirror pair |
|---|---|---|---|
| AN05B007 **missing**, left body 12976, 5,746 in / 28,054 out | Right 517410, 0.063 / 0.133, 3,760 / 8,846. It is annotated central intrinsic. | Right GNG555 512456, 0.598 / 0.274, 1,986 / 7,867. Its left GNG555 counterpart scores 0.636 / 0.257. | AN_GNG_109 roots 720575940640096976 L and 720575940613958194 R, 0.933 / 0.918. L 224 / 3,840, R 245 / 4,230. |
| AVLP030 **missing**, right body 12561, 10,680 in / 17,421 out | Left 525355, 0.278 / 0.155, 1,526 / 2,511. Its FlyWire labels are CB1273 and CB2542. | Left AVLP215 10319, 0.467 / 0.405, 18,067 / 32,231, with matching MaleCNS and FlyWire AVLP215 labels. | AVLP030 roots 720575940626510169 L and 720575940614175742 R, 0.923 / 0.907. L 4,652 / 3,294, R 5,370 / 3,588. |

- AN05B007 is an ascending neuron. It receives 322 right / 321 left AN19A018 contacts and sends 282 left / 215 right to GNG117. The GNG555 lookalike shares AN19A018 input (159 right / 144 left) and primarily outputs to DNg96, DNg75 and DNg16. The strongest right input-only match is GNG166 16370 (0.804 / 0.128), which also has a left counterpart. The strongest unknown-side joint match is GNG298 520816 (0.493 / 0.217), an intrinsic neuron.
- AVLP030 sends 203 contacts to right SLP230 and 229 to right AVLP520. Untyped 525355 primarily outputs to right atlas group 18768 (68 contacts), CB1189 (53) and CB2458 (49). The strongest unknown-side joint match 380338970 (0.240 / 0.148) has just 40 / 19 total contacts.
- Identified features cover 5,381 / 10,631 of the source input/output for AN05B007 and 10,375 / 6,718 for AVLP030. In each case about 38% of outputs enter the cosine. The independent review supports “missing” as a verdict for the pinned map. An unidentified fragment or an untraced homolog remains possible. The static counts have no trial variability and make no causal claim.

The off-by-default setting is `malecns_mirror_extra`. The on condition sets it to `["AN05B007", "AVLP030"]`, creating right 9000012976 and left 9000012561. The off condition sets it to an empty list. CB0683 remains under its existing setting. No held-still trials have been run.

## Result (2026-12-07 07:02 PT; seeds 129-144, n=16 per condition and level; replicate checks identical)
Deviation: a first launch at 05:30 was stopped by hand after a few trials (to rerun 8 walking-pilot trials first)
and set aside unused (runs/mirror-extra/results-stopped-0530); the scored run started fresh at ~05:57.
Pre-set verdict: **FAIL at both levels** (input and replicate gates pass; mirrors present only in "on", 166,703 vs
166,701 cells, and active: e.g. at 0.17 "both" 36.6 and 18.8 spikes).
| level | lean off (mean / SD / SE) | lean on | one-sided DNa02 ipsi/contra, off (left stim; right stim) |
|---|---|---|---|
| 0.17 | -0.63 / 2.50 / 0.62 | +0.63 / 3.03 / 0.76 | 6.25/-0.12; 5.56/1.56 |
| 0.044 | +3.19 / 3.17 / 0.79 | +3.38 / 3.38 / 0.85 | 0.0/0.0; 0.56/-0.12 |
Reading (independently reviewed, numbers reproduced, no scorer bugs; corrections applied): no change from the two
mirrored cells beyond noise at n=16. At the strong level the equal-smell lean is not distinguishable from zero in
either condition. At the weak level it persists (~4 SE from zero) and is a both-antennae, non-additive effect: with
smell on both antennae the left turn cell fires 4.4 vs 1.0 on the right, while smell on one antenna drives almost
nothing.
Cannot show: whether the synthetic mirrors have the right synapse counts; other missing cells; walking; either
mirror alone; lean effects smaller than ~3 spikes.
