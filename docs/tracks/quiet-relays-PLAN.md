# Are the never-recorded relay cells too quiet? (written 2026-12-16 16:50, before any run)

Owner 2026-12-16 16:31: "Yes, reopen it" (the frozen v11 recipe).

What the fitted numbers show (qr_stats.py, reads files only): each cell type has a resting drive and a gain. About 3,500 central types with no recording still sit at their starting placeholders: gain median 1.0, drive median about 0, in 4/4 brains. Types with recordings ended elsewhere: wind cells drive about 5.5 and gain about 1.4; recorded lateral-horn types gain 1.1 to 1.95; recorded MBONs drive 6 to 9. So the quietness of unrecorded cells comes from a default, not from data. Whether it causes the missing turn is the question here.

## Step 1: where is the route cut? (qr_test.py push)
Frozen Q31-34, held still, walking legs, heading peak in, steady clean wind 2 s, then +40 Hz in ONE group: UpWiN, SMP108, FB6D, hDeltaC, hDeltaB+D+E, or 14 random never-recorded central cells (control). Winds +-45, +-90, +-120, none (mirrored). 8 headings.
Measure: turn toward the wind minus 'nothing', first 333 ms (main). Real flies: activating UpWiN, SMP108, or hDeltaB/D/E together promoted upwind walking (Aso 2023).
A group "works" if mean >= 8 deg/s, 95% t interval over 4 brains above 0, and above the random group. If groups beyond SMP108 also fail, waking the first relay alone cannot repair the turn: this counts against the idea as a sufficient cause.

## Step 2: is quietness the cause? (qr_test.py wake)
One factor: never-recorded central types only (cb_intrinsic, no class, recorded types left out; not the compass/goal circuit). Arms: rest +5 Hz; gain x1.5; both; both applied to never-recorded nerve-cord types instead (control). The sizes are the rounded middle of the recorded types above: a diagnostic, NOT a repair and not a measured value for these cells.
In each: nothing / UpWiN +40 / random 14 +40 / vinegar 0.135.
Idea supported if, in a central arm, UpWiN-caused turn passes the rule above and does not in the cord arm. Partial support if only SMP108's response rises (>= 5 Hz in 4/4) without a turn. Counts against: neither.
Reported too: share of silent central cells, cells above 100 Hz, DNa02 rest (the change may wreck recorded behaviour; that would rule an arm out as a repair).

## Step 3, only if step 2 supports it
Replace the placeholders with measured values (literature search running, lit/quiet/), refit, full recording check, then the turn and memory tests with their old pass rules. No pass rule is loosened. No measured value found = no repair of that kind; report it.

Cannot show: n = 4 fits of one animal's map; no hunger; cells matched by name; held still.

## Result (2026-12-16 19:10; frozen Q31-34, n = 4, mean and 95% t interval, deg/s toward the wind, first 333 ms)
**Step 1, where the route is cut.** Nothing passes (needs >= 8, interval above 0, above random).
| +40 Hz in | turn caused | 333-1000 ms |
|---|---|---|
| UpWiN | 0.09 (-0.18 to 0.35) | 0.11 (-0.31 to 0.53) |
| SMP108 | 0.27 (-0.56 to 1.11) | 0.30 (-1.29 to 1.88) |
| FB6D | 0.10 (-0.06 to 0.26) | 0.13 (-0.09 to 0.36) |
| hDeltaC | 0.15 (-1.69 to 2.00) | 0.12 (-2.61 to 2.85) |
| hDeltaB+D+E | 2.40 (-1.79 to 6.59) | 4.98 (-5.09 to 15.04), per brain 0.2, 1.7, 3.8, 14.2 |
| random 14 | -0.13 (-0.62 to 0.36) | 0.46 (-2.43 to 3.35) |
Waking SMP108 fully (to +40 Hz) on its own does not turn the fly in clean wind, so waking this cell alone is not a rescue. Not tested: SMP108 awake together with UpWiN or vinegar. hDeltaB+D+E has the same sign in 4/4 but is far from the rule.

**Step 2, is quietness the cause? NOT SUPPORTED by the rule set beforehand.**
| arm | UpWiN-caused turn | SMP108 answer to UpWiN, Hz | silent central cells | cells > 100 Hz | DNa02 rest, Hz |
|---|---|---|---|---|---|
| as fitted | 0.09 | +1.8, 0, +0.9, 0 | 29-46% | 0-70 | 19-22 |
| rest +5 | -0.02 (-0.11 to 0.07) | +1.9, 0.7, 0.9, 0.7 | 2-7% | 5-86 | 25-35 |
| gain x1.5 | -0.11 (-0.58 to 0.36) | +2.3, 0, 1.4, 0 | 28-36% | 43-620 | 33-48 |
| both | -0.16 (-0.64 to 0.32) | +2.4, 1.0, 1.4, 0.9 | 5-17% | 92-724 | 39-55 |
| both, cord cells | 0.12 (-0.14 to 0.37) | +1.7, 0.1, 0.9, 0 | 30-47% | 0-14 | 19-21 |
Vinegar-caused turn does not appear either: rest +5 -0.15 (-0.85 to 0.54); gain x1.5 -14.2 (-42.3 to 13.9); both -9.8 (-20.5 to 0.8).

**Unplanned observation, not a test.** With gain x1.5 the model turns hard toward clean wind (1-2 s window, includes no smell): 45 deg 82 (-4 to 168), 90 deg 75 (-7 to 156), 120 deg 27 (-5 to 58); per brain at 45 deg 35, 159, 77, 57, against 1.7, 2.1, 2.5, -8.5 as fitted. The cord arm does not (0.5 at 45 deg). The goal cells' output PFL3 has no common sign, but no arm interrupted the goal circuit, so the route is unknown. All three intervals cross zero. But vinegar then REDUCES the turn on average, many cells run above 100 Hz, and DNa02 rests above its recorded ~19 Hz. This is a wind reflex, not finding food, and not a usable repair.

**Anatomy and measured strengths (qr_share.py, observation).** UpWiNs give SMP108 388 contacts per cell, only 1.5% of its 25,234 inputs; with the fitted strengths +40 Hz adds a direct drive of only 1.78, 0.66, 0.95, 0.68 Hz (measured change 1.8, 0, 0.9, 0; threshold and feedback matter too). Dividing every cell's input by its total contact count is our modelling choice; Liu 2022 found contacts per cell SURFACE predict the response (R2 0.77). Worth testing. The one measured spike-to-spike ratio nearby (DM1 relay to a lateral-horn type, about 0.1 Hz per Hz, plot reading, cell match assumed) needs a gain of about 2-3 at our 3-6% share; our placeholder is 1.

**Literature (lit/quiet/answer.md, helper's reading).** Against a blanket increase: lateral-horn output neurons rest at median 0.115 Hz (n = 238). SMP108 itself has a recording: about 3.2 Hz before odor (n = 6, held near -60 mV); ours 13.4, 0, 0, 0. No usable rates for most SMP/SIP/SLP/CRE types.

**Decision by the plan:** step 3 (refit with changed placeholders) is NOT started; its condition was not met.
Cannot show: that stronger single links (not a uniform factor) would not work; other gain sizes; hunger is absent; cells matched by name; held still; n = 4 fits of one animal.

## Independent check (Astra, 2026-12-16 19:15; lit/quiet/check_answer.md)
Tables reproduce; no leak between arms; the changes and forced cells really arrive. Wording corrected above on three points. Notes: '333 ms' is 340 ms (17 steps of 20 ms); the 'both' arm changes two settings; the cord control changes 2,993 types against 6,782; this run did not save raw wind-side turns (the turn-starter rerun did check mirrored inputs).
Suggested next: one held-still replay, vinegar or clean air in mirrored wind, following smell x wind stage by stage against the published recordings (AD1b2, then hDeltaC/K, then the turn cells) to find the first place it is lost.
