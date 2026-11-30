# What a hungry fly does on arrival at a small food spot: literature check (2026-11-29)

No code. Read via Europe PMC / PMC. "Full" = full text read; "abstract" = abstract only.
No quotes beyond a few words. Anything not looked up is marked UNVERIFIED.

## Bottom line
1. No paper I could read gives a leg-contact-to-stop deceleration profile, a head-over-food stepping sequence, or an arrival-to-proboscis-contact latency in seconds. Those exact numbers are UNVERIFIED / not found.
2. What is measured is coarser: how close the HEAD is to the patch centre when feeding starts, a 3 mm "encounter" radius, speed classes, and the fraction of encounters that end in a stop.
3. Real flies end up with the head INSIDE the patch (see 1b), not 0.5-1 mm short. Our stand-in stopping at first foot contact with the mouth short does not match this; the real fly continues until the head/proboscis is over the food.

## 1. Corrales-Carvajal, Faisal, Ribeiro 2016, eLife 5:e19920 (PMC5108593). FULL text read.
Setup (Methods, "Behavioral box and arena design", "Tracking algorithm"):
- Arena: flat inner area 50 mm diameter, lid 2.1 mm above floor, 9 yeast + 9 sucrose patches, 5 uL, about 3 mm diameter (about one body length), 180 g/L. Mated/virgin females, various diets (hunger state varied by amino-acid challenge, not simply starved).
- Camera 50 fps, 1 pixel = 0.155 mm, body about 19 px (about 3 mm). Head position was found by custom software: first frame picked by hand, then propagated by a proximity rule. Raw tracks were Gaussian-smoothed 16 frames (0.32 s); head speed for classification smoothed 60 frames (1.2 s), resting bouts 2.4 s. So anything faster than about 0.3 s (such as a deceleration over a few leg steps) is smoothed away. They state tracking was checked against manual annotation (I did not extract the error figure: UNVERIFIED).
Definitions:
- Speed classes: rest 0-0.2 mm/s, "micromovement" 0.2-2 mm/s, walking above 2 mm/s. Sharp turn = angular speed above 125 deg/s with body speed below 4 mm/s.
- Encounter: head crosses 3 mm from patch centre. Reason given: in 107 hand-annotated feeding events, 3 mm head-to-centre was already close enough for leg contact (Methods, "Food encounters, micromovements, and visits").
- Food micromovement: micromoving with head within 2.5 mm of centre. Reason: 95% of first proboscis extensions occurred with head below 2.5 mm (Fig 1-fig suppl 1D). So the visit is defined by HEAD position, not body or feet.
- Visit: consecutive micromovements while the head stays within about 5 mm (Fig 1D inset); consecutive encounters merged if the head moved 0.31 mm or less in between.
- Hand-annotated behaviour during food micromovements: 92.2% feeding on yeast, 70.6% on sucrose (rest mostly grooming). About half of hand-labelled feeding bouts fell in the micromovement speed class, the rest below 0.2 mm/s (Fig 1-fig suppl 1B,C).
Stop vs pass:
- "Stopping probability" = fraction of encounters that become visits (Fig 3C). It depends on internal state (mating, amino-acid deprivation); the text gives no number, only figure panels. Numeric values: UNVERIFIED (not read off the figure). Encounter rate per minute of walking was about constant across states (Fig 3B). So flies do walk past patches without stopping, and the fraction is modulated by state.
- Deprived flies went deeper into the patch during a visit (smaller mean minimum head distance to centre, bigger area covered, Fig 4D,E); fed flies stayed at the patch edge (Fig 4C).
- Speed inside versus outside patches: histograms in Fig 1-fig suppl 1A (figure only; numbers UNVERIFIED).
Not given: latency from first contact to proboscis extension; deceleration distance/time; stepping/turning to bring the head over the food.

## 2. Sapkal et al. 2024, Nature 631:? (PMC11446846), "Neural circuit mechanisms underlying context-specific halting in Drosophila". FULL text read (Fig 5f-h, Extended Data Fig 8f-i, Methods). Authors: Sapkal, Mancini, Kumar, Spiller, Murakami, ... Bidaye.
- Starved females, small sucrose blob (about 3 mm) in the centre of a large arena. All control flies slowed on first encounter; the paper says they could detect the blob by texture and consume it.
- Interaction = fly within 3 mm of blob centre; food zone = 6 mm diameter circle. Data aligned to a hand-annotated frame of first finding the sucrose. Stopping = smoothed translational speed below 1.5 mm/s (threshold from earlier work).
- Silencing "forward-going" halt neurons (FG) or BB gave shorter stopping bouts and higher speeds near the blob (Fig 5g,h). Controls: stopping bout within 5 s of encounter; the text gives no seconds figure (UNVERIFIED, figure only).
- Mechanism: sugar taste neurons recruit the halt pathway (walk-OFF), separately from the proboscis-extension pathway; silencing halt neurons did not change proboscis extension in tethered flies (Ext Data Fig 8j). Useful for us: halting and eating are separate circuits, so "stop" is not the same event as "mouth on food".
- Tracking frame rate and error for the food-blob assay: "as described above" in the paper; I did not locate the numbers (UNVERIFIED). The leg-tracking part (Anipose/DeepLabCut, error under 4 px) is a different experiment.

## 3. Local search papers (what happens AFTER the fly has fed; not the arrival moment)
- Kim & Dickinson 2017, Curr Biol 27:2227: ABSTRACT ONLY (full text not in PMC/Europe PMC; UNVERIFIED beyond abstract). Hungry flies repeatedly leave and return to a food drop; path integration explains it. Nothing on arrival kinematics in the abstract.
- Murata, Brockmann, Tanimura 2017, J Exp Biol 220:3231 (note: J Exp Biol, not Sci Rep): ABSTRACT ONLY. Pharyngeal sugar taste triggers local searching after ingestion; flies move in circles and return to the drop position.
- Brockmann et al. 2018, Front Behav Neurosci 12:280 (PMC6279864): FULL text read. Flies were placed next to the drop and started feeding by the experimenter, so arrival is not observed. Camera 30 f/s (40 f/s for dark). After feeding, flies walk in fairly straight runs with sharp turns made during short stops; staying time longer with sugar than water.
- Corfas, Sharma, Dickinson et al. 2019, Curr Biol (PMC6532790; "Diverse food-sensing neurons trigger idiothetic local search"): partial read of PMC page. Camera 30 fps (tracking data resampled to 20 Hz). Optogenetic activation of sweet/yeast/NPF neurons causes slowing or complete stopping, then local search; real-food arrival not measured. Author list of this paper: UNVERIFIED (I did not read the byline).
- JoVE 2023 protocol (PMC7615537): 40 fps; sugar drop 0.1 uL; activity = walking above 2 mm/s. No arrival kinematics.

## 4. Not found / not looked up
- Latency from arrival (or first leg contact) to proboscis contact in free walking: not found in any of the above. UNVERIFIED.
- Whether the fly steps forward or turns so the head comes over the food: not described in text of the papers read. The head-within-2.5 mm rule implies the head ends up on the patch before the first proboscis extension in 95% of cases (Corrales-Carvajal). The mechanism (step, turn, or leg-assisted reach) is UNVERIFIED.
- Likely better source for the leg-contact-to-proboscis sequence: Thoma et al. 2016 Nat Neurosci (already in project; our own note says its on-sugar walking values are probably tracking noise) and the foot-taste PER literature (e.g. McKellar 2020, already in project). Not re-read here.
- Zero-cost next step if we need the numbers: Corrales-Carvajal Dryad data (head and body tracks, 50 fps) would allow our own measurement of speed versus head distance on arrival. Not downloaded; size not checked.

## What this means for the simulation (suggestion, not a decision)
- Count a "visit" by head position (head within about 2.5-3 mm of the patch centre), as the real literature does, not by first foot contact.
- Real flies sometimes pass without stopping, and the stop fraction changes with hunger state (so not 100% stop).
- The real fly's head ends up on the food; our 0.5-1 mm short result is a real discrepancy, not matched by real data.

## Measured from the real tracks (2026-11-29, scripts/real_arrival_analysis.py)
Corrales-Carvajal 2016 Dryad data (downloaded 2026-11-29 with the owner's approval; 836.5 MB zip,
md5 f69801f52514e4a64aae14e111b46c1a; in ~/.cache/fly-reembodiment/data/corrales-carvajal-2016),
146 Canton S flies, 50 frames/s, 0.155 mm/pixel; sucrose patches radius 1.50 mm; the dataset's
own "patch_feeding_radius" is 2.5 mm. Body speed smoothed over 0.1 s; stop = body speed below
0.5 mm/s with the head within 3 mm of the patch centre, within 3 s of the head entering 3 mm while
walking in (median speed above 2 mm/s in the second before).
- Sucrose: 26,140 walk-in encounters; 11,482 (44%) stopped within 3 s (median 0.28 s after entry).
- Head distance outside the patch edge at the stop: 10/25/50/75/90th percentiles -0.26 / 0.07 /
  0.46 / 0.94 / 1.31 mm; only 21% with the head over the patch; 53% within 0.5 mm outside.
- Mean body speed around the stop (every 0.1 s from -0.6 to +0.4 s): 10.6, 10.8, 10.6, 9.8, 8.0,
  4.1, 0.4, 0.9, 1.6, 2.4, 3.2 mm/s: about 0.3 s from walking to stopped, the head moving about
  1.2 mm meanwhile (3.2 -> 2.0 mm from the centre).
- Yeast: 21,655 encounters, 24% stopped; head at stop 0.76 mm outside the edge (median).
Reading: real flies stop about where our fly does (our short tests: head 0.0-1.4 mm outside), and
the paper counts feeding with the head up to 1 mm outside the patch edge (95% of first proboscis
extensions). Ours needs the mouth tip over the sugar, so the difference is the reach from where
it stops. Why real flies reach that far (proboscis length, the patch spreading wider than its
nominal size, or tracking of the head centroid) is not known from these data.

## How often real flies near food reach it (2026-11-29, scripts/real_reach_rate.py)
Every time a real fly's head came within 4 mm of a patch centre (from farther away): within 30 s
its head got within the dataset's feeding radius (2.5 mm) in 57% of 49,762 sucrose approaches
(51% of 44,831 yeast), and over the patch itself in 26% (yeast 20%). Similar across the five
diet/mating groups (sucrose 53-59%); these flies were protein-deprived or not, never sugar-starved,
so this says nothing about sugar hunger. Our candidate on fresh seeds got its mouth within reach
in 2 of 8 trials (each trial usually has several approaches within 4 mm), so at close range our
fly converts approaches into reaching food less often than real flies do.
