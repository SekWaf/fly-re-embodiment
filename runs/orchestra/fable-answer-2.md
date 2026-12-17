**Main finding, which changes all four answers:** at 15 Hz, wind brakes both turn cells; the +8 deg/s is a small left/right residue of that brake, with one arm back at the floor.

DNa02 Hz, walking mode on, left/right cell (my tally from `runs/walkmode/w1,w2/trials.json`, 7 of 8 seeds; seed 130 not read):

| | wind off | wind from left | wind from right |
|---|---|---|---|
| no smell | 18.0 / 19.9 | 15.4 / 12.9 | 3.1 / 5.2 |
| smell 0.044 | 17.9 / 16.9 | 15.2 / 12.3 | 3.1 / 3.3 |

Wind from the right removes about 80% of the firing, wind from the left about 25%. The downwind cell is cut more, which is where the "toward the wind" sign comes from. Input check (b) looked only at the wind-off arm (`walkmode_score.py:43-48`), so "DNa02 at 17.9/19.5 Hz" (`walkmode-wind-PLAN.md:78`) does not hold in the wind arms.

## 1. Is it real, what limits it, next test
- **Real as a difference, not as steering.** H is nonzero (8.5, SD 5.15, n = 8, t ≈ 4.7), but it failed its registered bar, so it is an observation that needs fresh seeds.
- **The limiter is the floor, not the decoder.** With wind from the right the cells sit at 3–5 Hz again, the condition walking mode was meant to remove.
- **Wind gain 40 Hz:** my guess is it lowers H, because both arms would hit the floor.
- **DNa01:** silent in every arm (0–3 spikes per 4 s) and its gain is 1, so lifting it adds at most about a quarter of DNa02's effect per Hz. It is not the lever.
- **Decoder gain:** `motor.py:16-18` records a two-cell slope of about 7 deg/s per Hz of left-minus-right difference, but the code applies 4 to that difference (`motor.py:237`). If Fig. 3C is right, H would read about 15, still under 20. I could not check the paper (eLife blocked the fetch).
- **Next test:** held still, walking mode on, smell 0.044, wind gain 0/5/15/40 (all owner-approved sweep values) × left/right/front, on seeds 137–144, about 80 trials.
  - Score DNa02 left+right and H in every arm.
  - Register this prediction: the brake grows with gain, and H peaks at 15 or below and collapses at 40. H rising at 40 counts against me.
- **Real rate:** flies starting crosswind face upwind within about 1–2 s of odour onset, so roughly 50–100 deg/s of directed turning (Álvarez-Salvado et al. 2018, eLife 7:e37815). This is from memory and UNVERIFIED tonight; the model is about ten times below it.

## 2. Smell gating
- **Real route (from memory, UNVERIFIED):** mushroom-body and lateral-horn outputs → fan-shaped-body tangential cells → hΔC, which get wind direction from LNa → PFNa/p/m (Currier et al. 2020; Matheson et al. 2022) → PFL3/PFL2 → LAL → DNa02 (Westeinde et al. 2024; Mussells Pires et al. 2024).
- **My guess:** this route needs an active heading bump (EPG) and is silent here, so gating cannot appear.
- **Gating is untestable in tonight's data for wind from the right:** with smell both cells are floored (3.1/3.3 Hz), so "smell does not gate it" is not shown either way.

Analysis on the saved counts (rows follow `trials.json` order, `walkmode_run.py:124-131`), drive-on rows only:
- **A. Is the route alive?** Mean spikes per cell for EPG, LNa, PFNa/p/m, hΔC, FB tangentials, PFL3, PFL2, DNa03 and DNae005. If they are near zero in every arm, stop: the route is silent.
- **B. Gating contrast**, per type and seed:
  - W(odor) = ½[(L−R) wind left − (L−R) wind right], then G = W(0.044) − W(0), t over 8 seeds.
  - The same for the common mode: C(odor) = ½[(L+R) left + (L+R) right] − (L+R) off.
  - Read only the listed types individually. Brain-wide, |t| > 3 at df 7 gives about 60 false hits in about 3,100 types, so compare the hit count with that.
- **C. What brakes DNa02** (do this first, it costs nothing): the `female_lean_trace.py` method, drive = presynaptic spikes × synapses × sign onto each DNa02, wind right minus off and wind left minus off. Rank presynaptic types, then go one step upstream. This also shows why the downwind prediction failed.

## 3. Closed-loop pilot tonight: no
- Turn authority now depends on wind direction and side (80% vs 25% brake), and the front/rear arms were never run with walking mode. A walking result would be dominated by the lopsided brake and unreadable.
- At 0.5–1 mm/s the fly covers 4–8 mm in 8 s, so only heading could be measured anyway.
- The gain × direction held-still test predicts where a walking fly's heading would settle, more cheaply, and rule 3 requires it first.
- The held-still gate failed, and the owner's card puts the walking test after it.

Instead: analysis C, then a reviewed PLAN for the test in section 1. If you want one more arm, add a spike-matched one (left E gain × 110/157, left C × 22/46) to tell whether the lopsided brake is the antenna cell counts (E 157/110, C 46/22) or the wiring. Label it exploratory, since evening out counts is the owner's call under D-FLY-4.

## 4. What I think is wrong tonight
- **Result wording.** "Turns toward the wind, consistently but weakly" should read "wind brakes both turn cells, the downwind one more; with wind from the right they return to the floor". Add DNa02 rates per wind arm to the Result.
- **Mirror control.** Sides do swap without smell, but with smell the upwind difference exists only for wind from the left. Report each arm's shift from wind-off, not only H.
- **A second hand-set number.** The 2 mV × 177 Hz drive is one of many pairs giving 20 Hz, and the pair sets heading noise and sensitivity. The wind-off yaw SD of 12 deg/s is about what the drive's own shot noise predicts. Tell the owner.
- **The 20 Hz target** was measured in tethered flies, probably without wind. Whether real DNa02 drops in wind is unknown. Wind does make real flies pause (Yorozu et al. 2009, from memory), so a brake is not absurd, but 80% at arena wind speed looks too strong (guess).
- **Decoder gain 4 vs 7:** resolve from the paper before the next scored run, not after.