# Vision track: FlyVis in the FlyWire brain

Plain-English summary. Evidence files: `runs/vision/PLAN.md` (pre-registered test and result),
`runs/vision/summary.json`.

## What was built
- **FlyVis installed** (flyvis 1.2.0 plus its dependencies) into the existing `.venv-flyvis`
  (Python 3.12, CPU torch 2.15). The main `.venv` was not touched.
- **Pretrained models** downloaded with FlyVis's own command (`flyvis download-pretrained`;
  it fetches two zips from the authors' Google Drive, 9.6 MB in total, both checksum-verified)
  into `data/raw/flyvis/` (git-ignored through `data/raw/`): `results/flow/0000/000-049` are the 50
  trained networks, `results/umap_and_clustering` came in the same download. Network 000 is used.
  FlyVis finds this folder through the environment variable `FLYVIS_ROOT_DIR`
  (the worker sets it itself).
- **Speed**: FlyVis on CPU takes about 76 ms for one 20 ms window of both eyes (two 10 ms steps),
  so about 4x slower than real time on its own; the whole brain is far slower still.
- **Windows fix**: datamate (a FlyVis dependency) crashes on Windows when it writes its first file
  (it deletes an HDF5 file it still holds open). `flyvis_worker.py` patches that at run time; the
  installed package is unchanged.
- **FlyGym's 721 ommatidia per eye are exactly FlyVis's 721-column hexagonal lattice** (same
  orientation, same extent 15); checked in `vision_flyvis.ommatidia_uv`, which refuses any eye that
  is not. Frames go in unchanged apart from a re-ordering.
- **Hidden worker** `src/fly_reembodiment/flyvis_worker.py` (runs in `.venv-flyvis`, no window,
  pipes) and `src/fly_reembodiment/vision_flyvis.py` (`FlyVisClient`, `FlyVisSense` implementing the
  `Sense` contract, plus the column map and rate map). `tests/test_vision_flyvis.py` runs the whole
  chain with a fake worker, no torch.

## Undo steps (everything installed or downloaded for this track)
1. Delete the folder `.venv-flyvis` (it holds flyvis and all its dependencies).
2. Delete the model folder `data/raw/flyvis` (about 10 MB plus whatever FlyVis cached in it).
3. Optional: `uv cache prune` to free uv's download cache.
4. Remove the `.venv-flyvis/` line from `.gitignore`. (`data/raw/` was already ignored.)
Nothing else was installed or downloaded.

## How FlyWire cells are matched to FlyVis columns
The pinned annotation table has no column labels, so columns are derived (`scripts/build_flyvis_columns.py`):
L1-L3 get the position of their R1-6 inputs' ommatidia (the existing eye map); every other type is placed
at the synapse-weighted mean position of its already-placed inputs, round by round; one affine map per eye
(fitted so L1 fills the lattice one-to-one) turns that into the nearest FlyVis column. 44 of FlyVis's 65 cell
types are mapped (51,471 neurons); R1-R8 are the input, and Am, CT1, Mi3, Mi11, Mi12, Tm28, Tm30, Tm5Y,
TmY9, TmY13 and TmY18 are absent or single cells under FlyWire's names (Tm5a only partly placed).
Check against independent data: Mi1's own position in the medulla (fitted like the R7 map, no connectivity)
agrees with its connectivity-derived column to a median of 3 hexes (left and right eye), 39% / 26% within 2 hexes,
against a random-pairing median of 13-14 and 2-4% within 2. So columns are retinotopically right to a few columns,
not exact. Coverage: roughly 340-500 of 721 columns per type per eye are occupied (random placement of about 800
cells gives about 480).

## Rates (hand-made)
One linear gain per cell type, set by a stated rule that does not look at behaviour
(`scripts/flyvis_calibrate.py`): tonic 20 Hz at uniform grey, the type's 99th-percentile response to FlyVis's
flashes and moving edges maps to 80 Hz, ceiling 100 Hz. The 20 Hz is our own model's L1-L3 resting rate, not a
fly measurement. This is 44 gains plus two anchors, labelled hand-made, far fewer than the roughly 60 the
reviewers expected.

## Looming test (pre-registered, runs/vision/PLAN.md): FAILED
Giant fiber (DNp01) spikes in 0.6 s, mean of 8 seeds: loom 67.5, static disk 78.5, receding 65.8
(original brain). Shuffled wiring: about 10. LPLC2 and LC4 silenced: loom 65.6 (no change).
The giant fiber fires about 107 Hz on a grey screen, because the 20 Hz tonic drive on about 40,000
optic-lobe neurons pushes it; LPLC2 stays near 0 Hz in all conditions. So FlyVis gave the brain
a visual signal, but no looming-specific giant-fiber response, and the firing does not go through
LPLC2/LC4. Rules passed: R1 (trivially), R4a. Failed: R2, R3, R4b.
An exploratory rerun with tonic 0 Hz on new seeds 800-807 (runs/vision-explore) was started; its
result is not in this file.


## Follow-up (exploratory diagnosis, then registered rerun v2: runs/vision-v2/PLAN.md)
Run 1's grey-screen giant-fiber firing (about 107 Hz) came from my rate map: rest was the type average, but each column has its own grey activity,
and large gains turned those offsets into rates (14,594 optic cells driven at grey). The giant fiber's strongest excitatory inputs (DNp70) followed it.
Not the forced-spike drive (5 mV drive and 51,471 random neurons both ruled out). Fix: per-column rest and tonic 0 Hz (criterion: giant fiber < 1 Hz at grey).
Rerun v2 (new seeds 900-907): grey is now quiet (0 Hz), shuffled wiring about 0, silencing LPLC2/LC4 cuts the response, but the giant fiber fires most for the
static disk (26 spikes) and the receding disk (14), least for looming (2.4): it reacts to a large dark disk appearing abruptly, not to expansion. Rule R2 failed;
overall FAIL. Next: stimuli that separate onset from expansion (all three starting from the same small visible disk), and ask why LPLC2 stays silent
(check its T4/T5/Tm inputs; LC4 responds).
