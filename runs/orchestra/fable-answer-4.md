**Advisor answer 4** (read-only; shell was denied, so no wiring number below is computed — each check is for you to run)

## 1. Is dilution the most likely reason?
- **Partly, and it is unproven that it matters for the turn.** Even-split is real (`malecns.py:327-330, 449, 458`), and one third of the drive leaving a cell silent is plausible.
- **It is a cluster, not one cell.** These also respond on the left and not on the mirrored right: AMMC004 68 vs 1.6, CB0986 70 vs 5, DNb06 78 vs 0, ExR4 75 vs 0.4, GLNO 68 vs −2, DNp21 68 vs 0, WEDPN16_d 52 vs −1 (`mirror_break.csv:8, 114, 166, 285, 296, 258, 978`).
- **The copies do work elsewhere.** AMMC012 152 vs 154, AMMC026 340 vs 311, AMMC028 68 vs 69, CB3746 112 vs 113 (`:11, 18, 20, 129`), so a gross mapping bug is unlikely.
- **Some types respond more on the right.** AMMC030 23 vs 84, AMMC033 2 vs 44, DNge045 0 vs 70, GNG579 0 vs 58 (`:21, 23, 234, 352`). Even-split concentrates input where the left has more cells than the right, so this may be the same mechanism in reverse.
- **Dilution alone does not explain PS059.** A silent AMMC003 predicts no change, but mirrored E_right lowers PS059 on both sides by about 10 (`walkmode-mirror-PLAN.md:87`; `mirror_break.csv:843`). Something on the right actively inhibits.
- **Check A, annotations only:** for the 20 largest ipsi-gap types, count cells per group per side. Dilution predicts left-biased types have fewer left than right cells, right-biased types the reverse, and equal-count types respond symmetrically. If equal-count types also fail, dilution is rejected.
- **Check B, wiring plus saved counts:** per left target of E_left, tabulate the summed E weight, the number of counterparts, and the spikes of the left cell and of each right counterpart. Add status label and total input for 521009 and the three right cells (one big cell vs three fragments?).
- **Check C, the downstream link:** compare the weight from 521009 onto left PS059 with the weight from the three right cells onto right PS059, and PS059 onto DNa02 per side. If the right link is weak, no mirror rule will steer.

## 2. A mirror rule without dilution
- **One-to-one by best similarity is reviewable only where both sides have equal counts.** At 1 left vs 3 right, picking one cell is as invented as splitting, and it gives that cell three times a typical right cell's share.
- **Better for unequal groups:** split in proportion to each right cell's traced input from the real right JO cells of the same zone, with even split as fallback. The left sets the total and the measured right wiring sets the shares.
- **Freeze the rule from wiring alone** before any steering result, and report how much synapse weight goes to 1, 2, 3 or more counterparts.
- **Main risk:** the right hemisphere downstream is not a mirror of the left (section 1). Mirroring sensors may only move the problem one synapse on, and then the pressure is to mirror AMMC003, then PS059. Tell the owner about that slope.
- **Keep an "all onto one cell" arm as a diagnostic only**, never as the model.

## 3. Next 6 hours
- **Single most useful thing:** run checks A–C (about an hour, deterministic, no seed noise). Do the same counts in the female map: AMMC003 cells per side, and E → AMMC003 → PS059 weights per side. That shows which male side is the odd one using measured wiring only.
- **Then one registered held-still test on seeds 157–168**, paired with the mirror run:
  - E_left with 521009 silenced, as the necessity test. If the turn survives, AMMC003 is not the path and the dilution story is moot. Add AMMC004 if time allows.
  - Mirrored E_right under the proportional rule, and under the all-onto-one diagnostic.
  - Wind off, and E_left.
- **Do not switch to the female map.** Its setup has no wind input (`flywire-sides-PLAN.md:29`) and the left lean would floor-limit arms. Use it as a wiring reference.
- **Decisions to put to the owner:**
  - Answer D-FLY-5 first; nothing about wind matters without it.
  - D-FLY-6 restated: a mirror with a better split rule, a symmetrised wind path two steps deep (a bigger invention), or accept one-sided wind.
  - Ask the owner to download Yorozu 2009 and Suver 2019 by hand, to size the wind gain and the brake.

## 4. What is being done wrong
- **The readability gate sat on the baseline.** Wind-off right DNa02 was already 15.3 Hz in the gain test (`fable-answer-3.md:9`), and the gate is 15 (`walkmode-mirror-PLAN.md:45`), so "not readable" was close to a coin flip. Set the next gate from the seed spread, in a new plan.
- **"One cell carries all of the left response" is causal wording from spike counts** (`walkmode-mirror-PLAN.md:84`). There is no silencing arm, and AMMC003's place on the path to DNa02 has not been shown. Rule 3 applies.
- **The D-FLY-6 "Why" overstates** (`DECISIONS.md:9`). "Both antennae are alike" does not imply both hemispheres steer alike in this map.
- **The mirror run was unpaired with the groups run** (`walkmode-mirror-PLAN.md:35`). Reuse seeds.
- **The encoder's side mapping is still unverified** (`walkmode-groups-PLAN.md:87`). My memory of Yorozu 2009 is that side wind drives C on the same side and E on the opposite side, which matches the encoder — UNVERIFIED. "Toward the wind" depends on it.
- **The mirror report lacks a counterpart-count breakdown.** It would have flagged the 1-to-3 split before the run.