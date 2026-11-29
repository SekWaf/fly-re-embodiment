# How real flies turn sharply while walking slowly: literature notes

Date: 2026-11-29. Reading only. Nothing was simulated or downloaded to the data cache.
(The Rayshubskiy 2024 PDF, 4.2 MB, was saved by the fetch tool into the session's tool-results folder, not the data cache; I read it as text.)

How sources were read: "OPENED" = I fetched the page or PDF and read the text (several fetches were summarised by a small reader model, so numbers quoted from them are as returned, and a few were only partly read, noted below). "UNVERIFIED" = I did not open the source, or opened only an abstract or a search snippet.

## Short answer

1. Real flies do not turn only by slowing the inner side. Measured on freely walking flies, turning is done by both sides at once: outer legs take longer strides, inner legs take shorter strides (DeAngelis 2019 Fig 6; Yang 2024 Fig 1C). The outer-side lengthening is what makes a "swerve" (forward speed rises), the inner-side shortening is what makes a "pivot" (forward speed falls). Both exist, pivots are more common (389 vs 155 bouts, Yang 2024 Fig 1D-E).
2. For tight turns the legs do something extra. Strauss and Heisenberg 1990 (abstract only, via search snippet) say tight turns are made of two or three phases with backward, zero and forward translation of the body. The 2026 Gorostiza et al. preprint (abstract only) says: inner middle and hind legs shorten strongly (they become the pivot), skip steps, take lateral steps, and beyond a critical turning demand certain legs step backward in synchrony. Turns also need a speed decrease. So real sharp turns are slow by construction.
3. Descending neurons: DNa02 (inner side, mainly shortens ipsilateral strides) and DNg13 (lengthens contralateral, i.e. outer, strides). At extreme left-right DNa02 imbalance the fly is often walking backward, and "extremely fast turns are often associated with backward movement" (Rayshubskiy 2024 Fig S3). Flies walk backward about 15% of the time in those recordings (Fig S4).

## 1. Leg kinematics of turns

### DeAngelis, Zavatone-Veth and Clark 2019, eLife 8:e46409 (OPENED, first 100k characters of 245k)
- Turn analysis restricted to forward speeds 15-20 mm/s, the range with most turning data (Fig 6 legend). This means the paper does NOT characterise slow-speed turns well.
- At the highest yaw rates the net modulation of limb parameters is about 25% (Discussion). Turning is a minor modification of straight walking.
- Step frequency (Fig 6A-B): inside middle and hind legs have shorter swing and longer stance (they step slower); the other legs go the opposite way, slightly.
- Step length (Fig 6C and its supplement): outside legs lengthen with yaw rate; inside middle and hind legs shorten; inside front leg not significantly changed.
- Step direction (Fig 6D): inside front leg stance direction shifts by up to about 45 degrees; forelimbs push away from the path (crab-walking). Outside front leg shifts less.
- Crab-walking (heading not tangent to path) occurs mainly in high-yaw turns at slow to moderate forward speeds (Fig 1D and Fig 1 supplement 2). Joint yaw vs forward speed distribution shows flies turn across a broad range of forward speeds.
- Phase: turns are timed to the step cycle (Fig 7, Table 4).
- Forward speed is controlled mostly by stance duration on all legs; turning by limb-specific changes, so the two are separable.

### Yang, Brezovec, ... Wilson 2024, Cell 187:6290 (PMC12778575) (OPENED, characters 0-200k of 272k)
- Stride length vs yaw rate, bouts binned 20-50, 50-100, 100-150, 150-200 deg/s (n = 138, 454, 434, 151) (Fig 1C): outside stride lengths increase, inside decrease. The change is only about 5% of body length, repeated at roughly 10 Hz.
- Pivots (forward speed falls by more than 1 mm/s over the bout; n = 389) vs swerves (rises by more than 1 mm/s; n = 155) (Fig 1D-E). Selected bouts started at 10-15 mm/s forward speed and peaked at 50-150 deg/s. Outer lengthening is more prominent in swerves, inner shortening more in pivots. Front-leg step direction shift is larger in pivots (Fig S1B-C). The categories form a continuum.
- Bout length 0.3-0.7 s, onset/offset below 10 deg/s. Not reported: step frequency, backward steps, mean speed change. The paper restricted step analysis to forward-stepping legs, so it cannot show backward steps. Slow was defined as 1-8 mm/s.
- Outside stride changes are slow, inside changes abrupt and transient (Fig 6C).

### Strauss and Heisenberg 1990, J Comp Physiol A 167:403 (UNVERIFIED beyond abstract, which came from a search snippet; the Springer page would not open)
- Slight direction changes come from changing step length only. Tight turns consist of two or three phases with backward, zero and forward translatory components. Fast turns keep tripod coordination; otherwise the two body sides can decouple widely.

### Gorostiza, Custodio, Dubbert, Ito, Bockemuhl, Buschges 2026 bioRxiv 10.64898/2026.10.22.760936 (UNVERIFIED beyond abstract; read on Sciety. bioRxiv returned HTTP 429 on every attempt, so no figure numbers or numeric values)
- Two regimes, "arcs" (shallow) and "turns" (strong), forming a continuum.
- Arcs: longer outside strides, shorter inside strides, graded shifts of posterior extreme positions of front and inside middle legs. Step timing unchanged. Constant speed and angular velocity.
- Turns (needing a speed decrease, higher angular velocity): anterior extreme positions of front and middle legs shift; inside middle and hind leg amplitudes reduced strongly (the pivot anchor); skipped steps in inside middle and hind legs; lateral steps of inside middle legs; synchronized backward stepping in certain legs beyond a critical turning threshold.
- Which legs step backward and the threshold value are not in the abstract. This is the paper to read in full next.

### Mendes et al. 2013, eLife (PMC3545443) (OPENED, 100k of 147k characters)
- Straight walking only. Speeds 7.2-44.7 mm/s, commonest 28 mm/s. Step period falls with speed, plateau about 60 ms (about 16 steps/s) above 30 mm/s (Fig 2C). Stride length rises almost linearly with speed (Fig 2E). Slow flies (<20 mm/s) are 31% tripod, 25% tetrapod (Table 1). Not about turns; useful only for step frequency and stride bounds.

### Katsov et al. 2017, eLife 6:e26410 (PMC5526672) (OPENED partly, about 200k of 220k characters, through a small reader)
- Walking is a mix of 15 submodes. Sharp turns are submodes 3, 6, 7, 10, 11; some sharp-turn variants include sideways or backward movement at high velocity. One cluster traverses zero or near-zero forward speed. Mode III is slow side-slip, often after deceleration (7.3% of data). Median fly speed 2.0 cm/s. Rotational-velocity peaks every 250 +/- 110 ms (Fig 2E-F). No deg/s values for turns in the text. So there is evidence of in-place turning variants but not a quantified rate.
- Rotational and sideways velocity are strongly correlated (also noted by Rayshubskiy).

### Not opened
- Katsov and Clandinin 2008, Cruz et al. 2021 (I could not identify a paper matching "Cruz 2021 DNa02"; a search only returned Rayshubskiy 2024), Bidaye 2020 (opened PMC text, 100k of 177k characters, only found "unilateral P9 activation initiates ipsilateral forward turns", both forward and angular velocity increase; no leg or low-speed numbers), Cande 2018, Feng 2024, Cheong 2023: UNVERIFIED for anything beyond what Rayshubskiy 2024 says about them.

## 2. Do flies turn on the spot?

- Katsov 2017: yes in the sense that some sharp-turn variants have near-zero or negative forward speed (see above). Frequency not quantified in what I read.
- Strauss and Heisenberg 1990 abstract: tight turns include a phase with backward translation and a phase with zero translation. UNVERIFIED in full.
- Gorostiza 2026 abstract: turns require speed decrease; backward steps beyond a threshold.
- Rayshubskiy 2024 Fig S3B-C and S4 (OPENED PDF): very large left-right DNa02 differences go with backward walking, and the authors say extremely fast turns often include backward movement. Flies moved backward about 15% of the time in these recordings (Fig S4A, n=4 flies).
- Alvarez-Salvado et al. 2018, eLife 37815 (PMC6103744) (OPENED, 100k of 259k characters): after odor offset flies slow down and turn more (Fig 1F,G). Baseline ground speed 6 mm/s, odor-off speed modulation 0.8 mm/s, baseline turn probability 0.12 (turn = curvature above 20 deg/mm) (Table 2). Angular velocity noise s.d. 20 deg/s. The text gives no OFF angular velocity in deg/s; the values are only in the figure. The paper does not discuss turning in place or backward walking. Note the turn definition is per distance, so slower walking means a given curvature gives a lower yaw rate. That is a measured fact about the metric; whether real yaw rate rises after odor loss is not stated in the text I read.
- Demir et al. 2020, eLife 9:e57524 (PMC7609052) (OPENED, 100k of 185k characters): saccade-like turns of about 30 +/- 10 degrees, about 1.3 turns/s (waiting time 0.75 +/- 0.17 s), detected with angular speed above 150 deg/s (threshold range stable above 150). Walking speed and angular speed changed by under 10% between odor and no-odor blocks. Flies often stop (walk-to-stop rate 0.78 /s at baseline). Does not say whether they stop before turning; walking analysis threshold 2 mm/s. Mean walking speed not reported.
- Corfas, Sharma, Dickinson 2019 (local search, PMC6532790) (OPENED, 100k of 115k characters): stopped below 1 mm/s, walking above 3 mm/s; sugar-neuron activation slowed walking (Fig 4F). No turn rate or yaw numbers. Kim and Dickinson 2017 (Curr Biol 27:2227): UNVERIFIED, only a search summary seen.

## 3. Descending neurons during slow sharp turns

All from Yang 2024 (OPENED) unless stated.
- DNa02: firing precedes rotation and stride changes by about 150 ms (Fig 6A). Spike rate is inversely related to ipsilateral stride length (Fig 5). Unilateral activation shortens all three ipsilateral strides, mostly the return stroke, with rotation but no significant forward-speed change (Fig 4A-C). DNa02 spiking is higher when forward speed drops during steering (Fig 5E), and is minimally correlated with forward speed whether turning (above 25 deg/s) or not (Fig S7C).
- DNg13: spike rate is positively related to contralateral stride length (Fig 5). Current injection lengthens contralateral strides, both power and return strokes, rotation with no significant forward speed change (Fig 4G-I). Spiking is higher when forward speed rises (Fig 5E); weak positive correlation with forward speed (Fig S7D). Slower than DNa02 (Fig 6B). So: outer side sped up via DNg13, inner side shortened via DNa02. Neither is used routinely for speed control (Fig S7E-F, lateral shifts in the wrong direction).
- Bilateral DNa02 activation reduces forward speed without changing heading (Fig S6A).
- Rayshubskiy et al. 2024 eLife 102230 (OPENED PDF text): DNa01/DNa02 firing predicts rotational and sideways velocity but not consistently forward velocity (Fig 1E-G, S3). Turning velocity is linear in the left-right DNa02 difference. DNa02 is the transient high-gain one, DNa01 sustained lower-gain. Large left-right DNa02 differences go with backward movement (Fig S3B-C); DNa02 much more active than DNa01 on one side goes with backward walking (Fig S4A). Unilateral activation gives ipsilateral turns (Fig 8B-C). Bilateral inhibition of DNa01 or DNa02 lowers step frequency and raises swing distance (Fig 8H); DNa01 inhibition lowers forward velocity. In free walking, turns often include a prolonged stance of the inner back leg, i.e. a pivot on that leg (Fig 8F-G, threshold 20 deg/s for 100 ms). Numbers for gain (deg/s per spike/s) were not extracted.
- Not found anywhere I could open: a direct measurement of DN activity restricted to low forward speed (slow was 1-8 mm/s in Fig S7E-F, but numbers were not given). Whether the inner side is truly reversed (versus just shortened) during DN-driven slow turns: only the Rayshubskiy backward-walking link and the Gorostiza abstract suggest it.

## What this means for a per-side drive

Measured facts (from the above):
- Turning is asymmetric on both sides: outer strides longer, inner shorter. Size of the effect during normal turns is small: about 5% of body length per stride (Yang 2024), about 25% of limb parameters at the highest yaw rates (DeAngelis 2019), yet it yields 50-200 deg/s at 10-15 mm/s forward speed.
- Turns that reduce forward speed (pivots) are more common than turns that raise it (389 vs 155 bouts).
- The very sharpest turns in the literature involve the inner middle and hind legs becoming a stationary pivot, skipped steps, and, past a threshold, backward stepping in certain legs, plus a speed decrease (Gorostiza 2026 abstract, Strauss and Heisenberg 1990 abstract).
- Extreme left-right DNa02 imbalance coincides with backward walking, and flies walk backward about 15% of the time in those recordings.
- Real yaw rate and forward speed are only loosely coupled: DNa02/DNa01 predict rotation but not forward velocity (Rayshubskiy).

Inference (mine, not measured):
- A single drive number per side that is a one-sided slowdown tops out at low yaw rate when the fly is slow, because the inner side can only go from "slow" to "stopped". The measured sharp turns reach high yaw rate by sending the inner side below zero (backward or pivot) while the outer side keeps its normal forward gait, so the body moves slowly but rotates fast.
- A candidate rule for the model: let the inner side go negative as turn demand rises, but hold the outer side at its current forward drive instead of raising it to full. Forward speed is then roughly the mean of the two sides, so it falls, matching the slower, more-turning response after odor loss. This is consistent with a drive floor of -0.4; the literature gives no value for how negative. The yaw rate this produces should be checked against the 90-200 deg/s the brain requests, and against Gorostiza 2026 once its numbers can be read.
- Mapping to descending neurons: DNa02 is natural for the inner-side shortening/reversal, DNg13 for outer-side lengthening. If the brain model includes DNg13, its output should raise the outer side only modestly (it moves forward speed up slightly) rather than to full drive.
- Whether real flies do this at the very low forward speeds seen after odor loss (a few mm/s) is not directly measured in anything I opened; DeAngelis only analysed 15-20 mm/s, Yang 10-15 mm/s start speed. Treat low-speed behaviour as an extrapolation.

## What is still UNVERIFIED / next reads
1. Gorostiza et al. 2026 full text (figure numbers; which legs step backward; the threshold; speed and yaw rate during turns). bioRxiv was rate-limiting me; retry later or ask the owner for the PDF (free, small).
2. Strauss and Heisenberg 1990 full text (inner vs outer leg step lengths in tight turns).
3. Cruz et al. 2021, Katsov and Clandinin 2008, Kim and Dickinson 2017, Cande 2018, Feng 2024, Cheong 2023: not opened.
4. Alvarez-Salvado 2018 OFF angular velocity in deg/s (only in figures; remaining 159k characters not read).
5. Rayshubskiy Fig S4D (rotation vs DNa firing difference, forward vs backward walking) as a number.
