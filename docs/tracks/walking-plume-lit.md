# Real walking flies in odor plumes vs our food scene (2026-11-29)

Read by a helper through a summarising fetch of the eLife full-text XML (figures not seen);
spot-check numbers before relying on them.

## Demir, Kadakia, Anderson, Clark, Emonet 2020 eLife 9:e57524
"Walking Drosophila navigate complex plumes using stochastic decisions biased by the timing of
odor encounters". Arena 300 x 180 mm (VERIFY against the PDF), laminar wind about 150 mm/s,
ethyl acetate; smoke-visualised plume imaged at 90 Hz as a proxy for odor; encounter = smoke
above 2.5 SD of background.
- Flies experience odor about 11-15% of the time ("average perceived intermittency ~0.11";
  "~15%" of time in detectable odor; which condition each belongs to not found).
- Whiffs last about 200 ms on average, at about 4 Hz.
- Plume intermittency: about 1e-6 at the plume border, 0.12-0.39 on the centre line depending on
  distance from the source.
- Reaching the source (complex plume, fluctuating wind): 10.5% of real flies reached within 15 mm
  of the source. Arrival times not found in the text read.
- Walking speed was not changed by odor encounters.
- Data: Dryad doi:10.5061/dryad.4j0zpc87z, tracks and odor 1.75 GB, plume frames 28.7 GB (both
  over the 100 MB limit: need the owner's yes).

## Alvarez-Salvado et al. 2018 eLife 7:e37815
Pulse and waveform experiments (10 s ACV pulses, front moving at 11.9 cm/s), not a source-finding
task: no share of flies reaching a source and no time-in-odor figure. "When they lost it, they
began to search at the spot where they last smelled it": search snippet only, UNVERIFIED.

## Our scene (scripts/plume_stats.py, runs/plume-stats/summary.json)
Our plume (plume.PuffPlume, hand-set settings) is far smoother than the real one: on the centre
line 2-15 mm downwind the odor is above 0.01 for 91-100% of the time (real: 12-39%), in 0.0-0.2
whiffs per second lasting 4-100 s (real: about 4 per second lasting about 200 ms); even 8 mm to
the side 15 mm downwind it is above 0.01 for 53% of the time.

## Our fly (runs/find-food-confirm full8 and runs/find-food-diag, seeds 1300-1307)
- Before its closest pass of the first food the fly is in odor 65-100% of the time, and it comes
  within 1.2-4.2 mm of the food centre after 2.7-4.3 s in every trial.
- After the pass it is in odor only 0-6% of the time: it is upwind of the food (no odor there)
  for 47-100% of the rest of the trial and walks away, 20-60 mm by 30 s.
- In 2 of 8 full8 trials it stood still for 26 s with a foot on the sugar, 2.6 mm from the
  centre, and never ate (real-size patches fixed both).
- So "only 3-21% of the trial in odor" is mostly the time after missing the food, not lost
  tracking on the way in; real flies in a complex plume are in odor about 15% of the time.
