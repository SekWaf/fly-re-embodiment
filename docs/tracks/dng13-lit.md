# DNg13 and turning: what the literature gives (2026-11-29)

Short answer: **no usable rate-based gain in (deg/s)/(spike/s).** The one plot that relates DNg13 spike
rate to turning uses a rate normalised per cell (0 to 1), and the normalisation constant is not given in the
text I read. A slope per unit of normalised rate can be read, but it cannot be turned into spikes/s without
a guess.

## 1. Yang et al. 2024 (Cell 187, "Fine-grained descending control of steering in walking Drosophila", PMC12778575)
Read: full-text XML (text and legends) and the Figure 5 and Figure 2 images. Not read: supplementary PDFs
(Figs S1-S7 and Table S1; the PMC links returned an HTML page, not the PDFs), so any number only in them is UNVERIFIED.

- **Recording type.** Two kinds, not one:
  - Fig 2 (and S2, S3): **two-photon calcium imaging** (jGCaMP7s), right-minus-left dF/F, DNg13 n = 5 flies.
    Fig 2B plots rotational velocity against right-left dF/F, called linear, r reported; this is calcium, not
    spikes, in arbitrary dF/F units. No slope in spikes/s can come from it. Text says imaging SNR was low.
  - Figs 4G-I, 5, 6, S5, S7: **whole-cell patch clamp** (membrane potential and spikes) in walking flies on a ball
    (tethered). DNg13 n = 9 cells in 9 flies (6 flies for current injection, 5 cells for the Fig 6A filter).
- **Spike rate vs turning (Fig 5B, read by eye from the image, UNVERIFIED to about 20 %).** x axis is
  "normalized spike rate" 0 to 1 (normalised per cell; method of normalisation not found in the text), y axis is
  rotational velocity in deg/s, positive = turning toward the recorded side. DNg13 thick (mean) line runs
  from about -40 deg/s at normalised rate 0.27 to about +33 deg/s at 1.0 (individual flies span about -110 to +55).
  That is **about 100 (deg/s) per unit normalised rate (points from -40 to +33 deg/s over 0.27 to 1.0)**.
  DNa02 in the same figure: about -55 to +50 deg/s over 0 to 1, about 105 per unit. Correlation r = 0.32 +/- 0.02 for DNg13
  and 0.42 +/- 0.04 for DNa02 (per-sample, so the scatter is wide; the curve is a binned mean).
  Note this is the single cell's rate vs ipsiversive rotation, not a left-minus-right difference.
- **Converting to spikes/s is not possible from the paper.** Facts that bound it: depolarising current drove
  DNg13 to ">100 spikes/s" (Methods); DNa02 stride-locked modulation "about 15 spikes/sec (approximately 10 % of
  the cell's dynamic range)", i.e. DNa02 range about 150 spikes/s. If the DNg13 maximum were 100-150 spikes/s the slope would be
  about 0.7-1 (deg/s)/(spike/s) (my arithmetic, UNVERIFIED, depends on the guessed maximum). The same arithmetic for DNa02 gives about 0.7,
  against the project's 4 read from Rayshubskiy et al. Fig 2D: a factor of about 6 apart, so the two sources
  are not on the same footing (different normalisation, binning, or ball calibration; unresolved).
- **Leg effects (Fig 4G-I, 5D).** Depolarising DNg13 turns the fly toward the recorded side with no change in forward
  velocity (Fig 4G); contralateral (outer) strides lengthen in both power and return stroke, ipsilateral unchanged
  (4H, 4I); stride change is about 5 % of body length. Spike rate vs contralateral stride length
  (Fig 5D): r = 0.31 +/- 0.04, contralateral step-direction r = 0.39 +/- 0.03 (normalised rate again). Slow vs fast
  walking: DNg13 rate only weakly correlated with forward velocity (S7D, S7A); the contralateral stride length correlation
  is significantly weaker when the fly is not turning.
- **Timing (Fig 6A).** Rate change precedes rotation by about 150 ms; DNg13 rate fluctuations are slower than DNa02
  (wider autocorrelation, 6B); DNg13 spikes not locked to the stride cycle (6D).
- **Rest and range.** Fig 5A example: DNg13 fires continuously during walking at an estimated 40-60 spikes/s
  (read by eye from the trace, UNVERIFIED); DNg13 rate is higher walking than standing (S7A).

## 2. Other papers
- **Rayshubskiy et al., eLife 102230 (read through the earlier project notes, not re-read here):** surveyed DNa01 and DNa02 only; no DNg13 measurement found.
- **Aymanns et al. 2022 (eLife, population imaging of descending neurons during walking/odor):** UNVERIFIED, page could not be loaded; as I recall, DNs were imaged
  as bundles in the neck connective, most not matched to connectome types. Not a DNg13 rate source.
- **Bidaye/Laturney, Braun et al. 2024, Sapkal 2024, Cande 2018:** UNVERIFIED, not opened; none is known to me to give DNg13
  spikes against turning. Web search for "DNg13" returned only Yang et al. (and the Rayshubskiy preprint).
- Synonyms not checked beyond the name (Yang uses DNg13 with split VT027166-AD / VT009857-DBD; FlyWire type name DNg13).

## 3. Turning at low walking speed
- **DeAngelis, Zavatone-Veth and Clark 2019 (eLife 46409), read through a summarising tool (first 100k of 245k characters), UNVERIFIED in detail:**
  the paper does not analyse in-place or low-speed turning as a case; its turning leg analysis is restricted to 15-20 mm/s forward speed (Fig 6). There, outside-limb
  step lengths increase and inside mid- and hindlimb step lengths decrease with yaw rate (Fig 6C), the inside forelimb step length is not modulated,
  net stepping frequency modulation about 25 % at highest yaw (6A-B). Fig 1D notes crab-walking occurs "during high-yaw-rate turns at slow to moderate forward velocities" (centroid kinematics only, no limbs).
- **Corfas, Sharma and Dickinson 2019 (Curr Biol 29:1660):** local search; I only saw a summary (abstract-level). No leg-level analysis found; whether turning is by outer-leg speed-up: not found.
- **Katsov et al. 2017 (eLife 26410):** trajectory-level segmentation of walking; no leg analysis found; not opened in full. Whether turning at low speed uses faster outer legs: not found.
- So the literature I could reach gives no measured statement that very slow or stationary flies turn by speeding the outer legs; the outer-leg lengthening above
  was measured at moderate speeds (DeAngelis 15-20 mm/s; Yang free-walking bouts and ball walking at about 5-10 mm/s).

## Downloaded files (C:\Users\chese\.cache\fly-reembodiment\data\lit-dng13\)
- yang2024_PMC12778575.xml, 333,940 bytes (NCBI efetch full text)
- yang2024_nihms-2118063-f0005.jpg, 1,072,744 bytes (Fig 5)
- yang2024_nihms-2118063-f0002.jpg, 932,146 bytes (Fig 2, not used for numbers: calcium)
(Two other fetches returned HTML error pages and were deleted.)
