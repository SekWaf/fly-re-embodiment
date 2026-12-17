# For reviewers: where this project stands and what to attack

Written 2026-12-16. To continue the work rather than review it, see `HANDOVER.md` (setup, rules, where it stopped). Please look for mistakes in the method, the code and the conclusions, not only style.

## Goal
A simulated fruit fly (body: NeuroMechFly in MuJoCo) driven by a model of a real fly's wiring map (MaleCNS v1.0) finds food by smell and decides to eat. Senses go into the brain as in a real fly, and the brain's descending cells give the orders. Repairs may use only values measured in real flies. Two stand-ins are allowed: the search after losing a smell, and a targeted background.

## Honest status
**The fly does not find food by smell.**
- Smell input reaches the brain as intended (96 of 96 walks), and the legs turn as ordered within about 10%.
- Four practice brains pass every recording in the frozen gate. Outside that gate some cells do not match recordings: six memory-centre output types are nearly silent (real: 11-37 Hz at rest).
- The turn into the wind that vinegar should cause is about 0 deg/s on average in those brains. The pass line is 8 deg/s.
- In the last full walking test, with earlier brains taught to turn, food behind the fly was never reached (0 of 16). Food in front was reached 16 of 16 times with smell and 13 of 16 without, which is not a significant difference.
- Changing each of these did not bring back the average turn, under the settings tested: quiet relay cells, the left-out goal-circuit contacts, silent memory outputs, disagreeing goal cells. A part in the cause is not ruled out. The cause is not established.

## Read in this order
1. `docs/tracks/smell-wind-trace-PLAN.md`: the latest trace, with two failed cause tests.
2. `docs/tracks/quiet-relays-PLAN.md`, `left-out-connections-PLAN.md`, `turn-starter-PLAN.md`: the suspects tested before it.
3. `docs/tracks/confirm-cause-PLAN.md`: the recipe, its gate and its eleven versions.
4. `docs/tracks/signal-audit-PLAN.md`: senses in, orders out.
Older files in `docs/tracks/` are history and may be superseded.

## Code
| What | Where |
|---|---|
| Brain model (firing rates, one gain, bias and output strength per cell type) | `src/fly_reembodiment/brain/ratemodel.py` |
| Evening out the two brain halves | `src/fly_reembodiment/brain/even_halves.py` |
| Fit to recordings, then repair steps and gate | `runs/brain-audit/fit5.py`, `recipe6.sh`, `nav2.py`, `mem2.py`, `trim.py`, `v_gate.py` |
| Held-still smell and wind replay used by the latest tests | `runs/brain-audit/tw_on.py`, executed by `sw_trace.py`, `mb_test.py`, `gp_test.py` |
| Scoring | `runs/brain-audit/sw_read.py`, `mb_stats.py` |
| Walking test | `runs/brain-audit/s5_walk.py` |
| Practice brains and raw results | `runs/brain-audit/out/Q31.pt` to `Q34.pt`, `mb_test.json`, `gp_test.json` |

Not in the repository: the wiring map (download MaleCNS v1.0), third-party papers and their data files, and the all-cell recordings of the trace (about 20 MB per brain). The tests therefore do not run from a fresh clone until the map is in place. `runs/brain-audit/FROZEN.sha256` also lists some files that are not included.

## Where we most want to be proved wrong
1. **One number set per cell type.** Every cell of a type shares gain, bias and output strength, and inputs are divided by the cell's contact count. The model class can make the turn: three of four older brains that were taught to do it reach 34-51 deg/s, through cells outside the goal circuit (SAD005-008, DNge123 and others), with unrealistic rates and many missed recordings. Can it do so while matching the recordings?
2. **Under-determined fit.** About 3,500 central cell types have no recording and stay at default values. The four fits agree on the recordings and disagree on the direction of the turn.
3. **The turn score.** It is 4 x (DNa02 left - right) + 1 x (DNa01 left - right), in deg/s. Are the weights and the sign right? Are the 8 deg/s line and the use of n = 4 fits of one animal's map reasonable?
4. **Held still.** Most tests hold the fly still for 1-2 s with the compass set by hand. Real turns may need movement feedback, hunger or dopamine, none of which is modelled.
5. **The wind input.** Its shape between the measured directions is set by hand.
6. **Where to look next.** We found no recording of a cell whose left-versus-right wind response changes with smell before the first turn. If you know one, it would help most.

## Rules our tests must meet
One factor at a time; control and mirrored arms; show that the input arrives; plan and pass rule written before the run; at least four matched pairs with spread; limits stated; one independent check. Anything else is labelled "observation, not a test".
