# What turns a walking fly toward food smell? (2026-12-13)

Owner 2026-12-13 02:03: "I think this is a pretty straightforward research task, focusing on actual papers."
Full texts read in the relevant parts (not every figure or supplement): items 1, 2, 4, 5, 6. Item 3 and the addendum:
partly or from search summaries, as marked. Copies: ~/.cache/fly-reembodiment/data/lit-turn-to-food/ (about 25 MB).

## Answer
Mainly **smell switching on "turn into the wind"**. Comparing the two antennae is real, but it is an extra cue and is not
needed to follow a plume when there is wind.

## Evidence
1. Alvarez-Salvado et al. 2018, eLife 7:e37815 (PMC6103744). Freely walking flies. With the wind sensors glued, smell no
   longer changed upwind speed (n = 13 flies against 15 sham); they still walked faster in smell and turned more after it.
   So without wind sensing, smell changes pace and turning but gives no direction. Plume arena: 37 of 66 flies (56%) found the source.
2. Siliciano et al. 2026, Nature 657:443-454 (doi 10.1038/s41586-026-10827-7). Tethered flies in a virtual vinegar
   corridor. Lighting the smell cells of BOTH antennae at once plus wind was enough to follow the corridor upwind. The same light
   without wind kept flies inside it but with little progress along it. Authors: a two-sided comparison is not required.
   They follow the plume's edge, turning upwind inside and steering back from memory outside. Silencing compass
   cells (EPG) or goal cells (FC2) impaired this. FC2 pointed at the plume edge seconds before the fly turned.
3. Kadakia et al. 2022 (PMC10039482). Free-walking flies, light as smell. Flies also turn against the direction smell moves, by
   the timing difference between antennae (about 15 ms), without wind. Both antennae flashed together with wind still gives
   an upwind turn. The two effects add.
4. Gaudry et al. 2013, Nature (PMC3590906). Smell on one antenna makes a tethered walking fly turn to that side, starting
   about 70 ms after the smell cells respond; a 5% side difference is enough. So our side check tests a real reflex.
5. Matheson et al. 2022, Nat Commun 13 (PMC9360402). Smell cells of the mushroom body, lateral horn and fan-shaped body (incl.
   FB5AB) drive upwind walking but do not carry wind direction; wind arrives separately (PFN cells). Proposed joining point:
   hDeltaC. Silencing that line spared early upwind turning and broke only the later holding of the heading.
   2024 addendum (PMC10907363, search summary): the line may mostly label hDeltaK, so the joining cell is not settled.
   **The early upwind turn therefore has no identified circuit in what I read.**
6. Minnick et al., arXiv 2610.33881v2, 19 Nov 2026 (preprint). Closest work to ours: untrained female brain-and-cord map
   in the NeuroMechFly body, reaches 95% of smell sources (rewired map 18%). But the turn comes from a hand-written rule:
   left-right smell difference times one number read from the brain (approach minus avoid). The authors say this does
   not show "that the connectome computes the turn". It would not meet this project's success rule. I found no paper in
   which a wiring map alone steers a fly to food (not an exhaustive search).

## What a wiring map alone gets wrong
- **Resting activity.** In (6) DNa02 turns a fly by lowering leg drive on its own side, which does nothing in a silent network.
- **Electrical synapses** are missing from the map (6: giant fiber; also smell-relay cells).
- **Some excitatory local cells in the antennal lobe.** In (6), read at face value they lock the brain on: about two thirds of
  Kenyon cells fire with no smell; scaled to 0.15 the code becomes fly-like. Our evened map has the same imbalance
  (excitatory 216,510 against inhibitory 164,062 synapses, local to relay cells). Our fit corrects it by itself:
  inhibition leads about 1.75 to 1 in finished fits 30 and 31.
- **Gating.** (5) suggests smell may switch the wind signal at the output end of hDeltaC cells (axo-axonic). Our model adds inputs
  together and cannot do this. This is the authors' hypothesis, not a measurement.

## Our own map and runs
- Wiring shares (evened male map): FB5AB is 4.2% of hDeltaC input, wind cells PFNa/p/m 5.7%; hDeltaC is only 0.04% of PFL3 input,
  FC2 13.3%; hDelta types together 22.9% of FC2 input; PFL3 1.5% of DNa02 input. The route exists, through FC2.
- Spiking model (docs/tracks/nav.md section 3): smell reached FB5AB (73 Hz) and died before PFL3; wind moved nothing by 1 Hz.
- Held-still wind x smell test (docs/tracks/wind-still-PLAN.md): FAIL at all three wind strengths.

## What it means here
- H1 of the v4 plan (stronger smell on one side) tests a real but secondary reflex. H2 (smell + wind) is nearer to what finds food.
  The frozen plan is not changed: walking still needs both.
- [PROPOSED] After v4, fit the wind and compass route to recordings (wind-tuned PFN cells, EPG, FC2, PFL3, DNa02) before any further
  work on left-right smell. v4 fits none of these except DNa02, so an H2 fail would be expected and would not count against the route.
- A held-still test has no walking or heading updates, so it can show the first upwind turn but not holding a heading or returning to a plume.

## Not settled
- Which cells make the fast first upwind turn; whether hDeltaC or hDeltaK joins smell and wind.
- How much the side difference matters in the last centimetre, where wind near the ground may be weak. Not found.
- Whether enough recordings are public to fit the route. Not checked.
