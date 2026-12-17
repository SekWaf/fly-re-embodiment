# New approach proposal (2026-12-11, owner: "abandon your approach and find another one")

Status: [PROPOSED], waiting on the owner. Nothing in the fly model has changed.

## Why the old approach stalled (facts)
- Project start 2026-10-13; 377 commits, 50 test plan files. The recent walking test is 48 runs x 8 s,
  about 4 hours (earlier ones used 30 s runs).
- The brain is the whole male CNS as a spiking model with ONE overall connection strength. Other unknowns
  (per-type gains, resting firing, decoder scale) were set one at a time, each checked by a held-still or
  walking test. Many FAILs, each pointing to a new unknown.
- Observation (runs/new-approach/gain_lean.py; picture docs/results/2026-12-11-one-strength-turn-cells.png):
  in a simple rate model of the same wiring (one run per condition, one smell dose, end of 0.4 s), across six
  settings of that one strength (0.002-0.08), no setting made smell on either side drive the turn cell (DNa02)
  on its own side: left smell favoured the left cell only at 0.08 (1.25 vs 0/s), right smell the right cell only
  at 0.02 (168 vs 49/s). The female map's spiking model also had a one-sided bias without smell (left/right
  turn cells 51 vs 33 spikes per 2 s, 2026-12-07). This suggests, but does not prove, that one strength cannot
  give side-following steering (other settings, doses, timing and spiking dynamics untested).
- Literature (helper A, runs/orchestra/r7/answer-A-approach.md; checked by helper B): we found no adult-fly
  demonstration where the connectome takes smell in at the receptors and steers the body with its own
  descending cells. The closest (Minnick et al. 2026 preprint) steered by left-minus-right smell scaled by a
  connectome-derived "good/bad smell" signal, with a hand-written rule. The method that has worked for a
  connectome model at scale is FlyVis (Lappalainen et al. 2024): wiring fixed, 734 per-cell-type numbers
  fitted together on a task, then compared with recordings it was not fitted to.

## Proposal (default A)
1. Same male wiring, as a fast rate model (like FlyVis), with a small, regularised set of unknown numbers per
   cell type, shared by the left and right copies of each type (shared settings do not remove wiring
   asymmetries; they only stop one side getting its own settings).
2. Fit those numbers together, by an optimizer, to published real-fly recordings: Or42b smell-cell vinegar
   responses (Jung 2015), relay cells' same-side vs other-side ratio for the matching odor and glomerulus
   (Gaudry 2013: 1.86 DM1/ethyl acetate, 1.47 DM6/pentanoic acid), known resting rates; the sugar -> feeding
   command calibration as in Shiu 2024 (a model calibration, not a recording). Labelled "fitted". Several
   equally good fits are compared; the turning decoder is fitted separately and frozen.
3. Check, fly held still, against data NOT used for fitting, with mirrored and smell-off controls and checked
   input delivery: smell on one antenna raises the same-side turn cell (Rayshubskiy 2025, held-still
   recordings, raw data public); mirrored side flips it. Separately, in walking recordings the turn cell
   leads the measured turn by about 150 ms. Whole flies and doses kept back for this check.
4. Before food trials, held still: smell onset and loss crossed with wind from either side and no wind
   (real walking flies turn upwind at smell onset and search after losing it; Alvarez-Salvado 2018).
5. Only after those pass: one walking test to food.

Alternatives: B) keep the current model but replace one-at-a-time hand-setting with automatic sweeps
(faster, but the observation above suggests no single strength works); C) as Minnick 2026: brain decides
"good smell" and "eat", a published rule steers (fastest to a fly that reaches food, but the brain no
longer gives the steering order, which breaks the success definition of 2026-12-05).

## Costs and needs
- Measured: on the processor, the whole-brain rate model runs ~16 s per simulated second (forward only);
  running 48 trials together did not help. Fitting needs the graphics card: install a GPU build of PyTorch
  (about 2.5-3.3 GB download) into the project's own environment. Speed-up, memory fit and throughput are
  UNVERIFIED until benchmarked.
- First held-still proof (step 3): about 2-3 days of work (UNVERIFIED estimate). Reaching food in the walking
  test: unknown; we found no published example.

## What this cannot promise
- Fitting can find several settings that match the recordings equally well; the held-out checks are what
  tell whether the result is real.
- Fitted numbers are estimates from recordings, not direct measurements of each connection.
