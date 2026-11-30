# Sugar stop and local search: literature check (2026-11-29)

Source files: C:\Users\chese\.cache\fly-reembodiment\data\lit-check\ (thoma.xml, supp/, corfas_pmc.html). Status tags: READ = full text read; UNVERIFIED = not in the text.

## A) Thoma et al. 2016 Nat Commun 7:10678 (PMC4762887) - READ (full text and Supplementary PDF searched)

- Frame rate: NOT STATED anywhere (main text, Methods, Supplementary PDF). Methods only say fly behaviour was "video-recorded from above (Canon EOS 500D)"; the locomotion Methods ("Quantification of fly locomotion") say "Videos were acquired as described above".
  - UNVERIFIED from memory: the 500D records 1080p at 20 fps, 720p at 30 fps, 480p at 60 fps. Which mode was used is unknown.
- Velocity computation: frame to frame, NOT smoothed. Results text: velocities calculated "between consecutive frame pairs"; Fig 6e,f legend: ellipses fitted to flies, linear velocity from change in centroid position, angular from change in major-axis angle. Methods: nearest-neighbour pairing of ellipses in consecutive frames (max jump 7 mm, 90 deg); "change in position, angle, linear velocity, angular velocity and absolute angular velocity" computed from that. No filter, smoothing or dead-band mentioned.
- Tracking error (Results, Fig 6 section): 2.2 +- 0.2 deg body axis, 0.108 +- 0.006 mm centroid (~5% body length). How it was measured (vs hand annotation? what the "average error" is) is not described.
- Fig 6g,h = time series; 6i,j = pooled 30-60 s values (flies on 2 M sucrose arena-wide, n flies per video). I did not view the figure image; the 3 mm/s and 62 deg/s values are the owner's reading, not checked here.
- Noise-floor estimate (my arithmetic, not in paper): a difference of two independent position errors is about sqrt(2) x 0.108 = 0.15 mm per frame pair, i.e. 3.1 mm/s at 20 fps (4.6 at 30). Angle: sqrt(2) x 2.2 = 3.1 deg per pair, i.e. 62 deg/s at 20 fps (93 at 30), and the measure is |angular velocity| so noise does not average out. So IF the video was 20 fps and the errors were independent frame to frame, the reported on-sugar values equal the noise floor, and a fully stopped fly would read about that. Caveats: errors on a stationary fly are probably correlated between frames (same pixel pattern), making the true floor lower; the error figure may be a mean absolute or systematic error. Conclusion: on-sugar 3 mm/s and 62 deg/s cannot be trusted as real walking; read them as "at or near the detection floor, i.e. about stopped". The real information is the water-vs-sugar ratio, not the absolute values.

## B) Corfas, Sharma, Dickinson 2019 - READ (PMC6532790 full text via PMC; Europe PMC fullTextXML returned HTTP 500 repeatedly)

- Citation correction: this is Current Biology 29(10):1660-1668.e4, doi 10.1016/j.cub.2019.03.004, not eLife. (eLife 8:e45636 is a different paper, Musso et al., STROBE.)
- Supplementary figures S1-S4 (where the speed and stop details live) are NOT in the text I had; those parts are UNVERIFIED.

1. Legs only? NO test restricted to legs. Lines tested (CsChrimson, 33-42 h starved): Gr43a-GAL4, Gr5a-GAL4 (sweet); Ir76b (amino acid / many modalities); Or42b, Or59b, Orco (smell); ppk28 (water); NPF; R58E02 (PAM dopamine). Search triggered (Fig 1): Gr43a and Gr5a at standard starvation. Not triggered: Ir76b, Or59b, Orco, ppk28, R58E02; Or42b and NPF only "modest" residence, not significant search (but Or42b and NPF did search at 7 days starved, Fig 2/S3). Authors say Gr5a-GAL4 "only labels peripheral sugar-sensing neurons" and so non-pharyngeal sugar sensors suffice, but peripheral = labellum plus legs; no tarsal-only line (no leg-restricted driver, no leg-only manipulation) was used. Gr43a also labels pharynx/brain. They also report that Gr5a-type activation gives proboscis extension (Fig S4A).
2. Numbers (Fig 1, text): searches cover ~30 cm2 around the zone; cumulative distance walked per search ~30-300 cm (~100-1000 body lengths) before reaching the edge (Fig 1J); centred on the zone with many revisits (Fig 1G,I; counts are in figures, not text). Arena 118 mm diameter; activation zone perimeter diameter 5.67 mm; excursion threshold rings radius 5.67 mm (out) and 7.09 mm (in); light pulse 1 s on entry. Some search trajectories last only seconds and a few cm; others minutes and hundreds of body lengths (Fig 3A-C). Walking speed and turning rate during search vs before: NOT given in text (no mm/s or deg/s values). Stopped/walking criterion (Methods): stopped if speed <1 mm/s, walking if >3 mm/s (Schmitt trigger); camera 30 fps, tracking resampled to 20 Hz.
3. Stop first? Text says activation of Gr43a, Gr5a, Ir76b, ppk28 or NPF neurons "results in decreased locomotion or complete stopping" at search initiation, unlike Or42b (brief startle only) (Discussion, Fig S4B,C). Duration of the stop is NOT given in the text (UNVERIFIED, in S4B/C). Analyses exclude stopped time and time in the zone.
- Caution: this is optogenetic fake food, not real sugar on a leg.

## C) Free-walking speed or stopping right after a leg touches a small sugar spot (not ingestion)

- No clean study found in the time spent (Europe PMC keyword searches only; not exhaustive). Nearest:
  - Thoma 2016 above: whole arena covered with 2 M sugar; reduced linear and turning velocity after 30 s (steady state), not time-locked to the first leg touch. READ.
  - Corfas 2019: optogenetic stand-in; stop at onset reported, no numbers in text. READ.
  - Kim and Dickinson 2017 Curr Biol, "Idiothetic path integration in the fruit fly" (doi 10.1016/j.cub.2017.06.026): flies on a real small sugar/food drop, tracked locomotor statistics; I read only the abstract. Likely has speed near the drop in its figures. ABSTRACT ONLY, worth reading next.
  - Sapkal 2023/2024 Nature (PMC11446846): halting during feeding via walk-OFF neurons; abstract only; not a free-walking speed number.
