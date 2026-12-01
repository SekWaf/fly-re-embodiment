# Fresh-seed food test with verified mouth contact

2026-11-30. Protocol recorded before either arm runs.

Test whether the real15 fly eats in the same food scene on fresh seeds and whether changing only odor input affects verified feeding. The former 9-of-16 result was withdrawn because the head-centre reach rule counted feeding without the mouth on the sugar. In short check 3, trial 1403 spent 1 of its 20 feeding samples in contact, and trial 1404 spent 20 of 20 in contact. This test uses every sample in the simulated feeding interval.

## Arms

Run 30 seconds per trial on seeds 1600–1615, matched between arms. Use the 1.5 mm sugar radius and the same original scene as short check 3. The first patch starts about 27° off the fly's initial heading. The result can establish an odor effect in this scene. Testing how the fly locates food from farther away warrants a scene in which it has to turn.

- **real15** uses the measured odor input, the anatomical proboscis, and the two approved stand-ins for stopping on sugar and lowering the body.
- **blind15** runs with the same settings and seeds. Both antennae receive zero odor concentration and still sense wind.

## Outcomes

- A trial counts as having fed if any brain-triggered feeding interval has all 20 consecutive samples on the same sugar patch. Every sample must record an eating state, labellum contact, the tip within 1.5 mm of the patch centre, and the tip within 0.06 mm of the floor. The interval is the simulator's configured 0.4 seconds.
- The feeding target is at least 8 of 16 verified trials with odor and more verified trials than in the control arm.
- The odor comparison uses a one-sided exact test on the discordant, matched seed pairs. An odor benefit requires p < 0.05 in the direction of more verified trials with odor.
- Report the verified counts, the first verified time per seed, and separate counts of foot and mouth contact. Inspect offscreen close-ups against the trace before using a meal in a visual result.

Score once after all 32 manifests and configured settings are verified. Local command `uv run --frozen python scripts/find_food_test.py --study real-confirm summary`.

## Results (2026-11-30)

All 32 trials completed, each with 30 seconds of simulation. One application of the preregistered scorer produced these results. [Score and per-seed times](../../docs/results/food-confirm-2026-11-30/summary.json)

| Arm | Foot on sugar | Mouth touched sugar | Verified feeding |
| --- | ---: | ---: | ---: |
| With odor | 13/16 | 7/16 | 3/16 |
| Odor-blind control | 6/16 | 2/16 | 1/16 |

The with-odor arm fell short of the target of 8/16. Three seed pairs fed only with odor, and one fed only without odor. The one-sided paired exact p-value was 0.3125, above the preregistered cutoff of 0.05.

Each verified interval held mouth contact at all 20 samples. The offscreen replays matched the original position, yaw, contact geometry, and feeding flags through each interval. I checked each onset close-up.

| Arm | Seed | Verified onset (s) | Replay close-up |
| --- | ---: | ---: | --- |
| With odor | 1604 | 4.88 | [Image](../../docs/results/food-confirm-2026-11-30/real151604-mouth.png) |
| With odor | 1610 | 3.78 | [Image](../../docs/results/food-confirm-2026-11-30/real151610-mouth.png) |
| With odor | 1611 | 4.02 | [Image](../../docs/results/food-confirm-2026-11-30/real151611-mouth.png) |
| Odor-blind control | 1615 | 3.68 | [Image](../../docs/results/food-confirm-2026-11-30/blind151615-mouth.png) |

## Follow-up trace analysis

These analyses are exploratory. The closest antenna-midpoint approach to the first patch had a median of 1.54 mm with odor and 3.90 mm without odor. Fourteen odor trials and eight control trials got within 4 mm.

Of the 13 trials that failed to feed with odor, eight never brought the tip over the patch, one went over the patch without touching, and four touched for at most 0.04 s. Five of the eight horizontal misses had a foot on the sugar anyway. Their minimum tip-to-edge gaps while a foot was on the patch ranged from 0.14 to 1.76 mm, with a median of 0.69 mm. In the four brief-touch trials, the longest touch started with the brake off. On the next sample the tip rose above the height cutoff while still inside the patch horizontally. [Trial-level geometry](../../docs/results/food-confirm-2026-11-30/contact-diagnostics.json) · [Stop intervals and contact losses](../../docs/results/food-confirm-2026-11-30/stop-diagnostics.json)

### Reconstructed miss in seed 1605

I replayed a representative foot-contact miss and recovered the articulated pose. At brake release (6.06 s), the left front and left middle feet were inside the sugar patch. The labellum tip was 0.004 mm above the floor and 0.715 mm outside the patch edge. The sugar centre lay 2.213 mm left and 0.097 mm behind the tip in the body frame. The head centre was only 2.225 mm from the patch centre, inside the withdrawn head-based feeding radius. One second later, the tip was 3.852 mm from the patch centre. [Offscreen close-up](../../docs/results/food-confirm-2026-11-30/real151605-miss.png) · [Pose measurements](../../docs/results/food-confirm-2026-11-30/real151605-miss-geometry.json)

## Body movement after a real fly resumes walking

I reanalyzed the cached tracking data for the same 3,363 sucrose-side stops across 146 flies, using the existing body-speed cutoff of 0.5 mm/s over 0.2 s and a minimum stop of 1 s. I kept the 3,184 stops that ended with the tracked head beyond 2.5 mm and had stayed outside that radius during the stop. At 0.5 s after release, 1,526 bodies had moved at least 0.5 mm. In that set, 988 moved at least one tracking pixel closer to the patch and 367 moved at least one pixel farther. Median radial gain was 0.47 mm. At 1 s, median radial gain among the 1,851 qualifying movers was 0.30 mm. Their total body displacement had a median of 1.97 mm and an interquartile range of 1.03–4.06 mm, which spans the 2.16–3.42 mm of total displacement in the simulated misses. Using the pose at the release instant, the thorax moved farther from sugar in four of the five simulated misses and finished 0.04 mm closer in the fifth. [Corrales-Carvajal et al. tracking data](https://doi.org/10.5061/dryad.s58qh) · [Animal-track analysis](../../docs/results/food-confirm-2026-11-30/stop_release_direction.json) · [Simulated release analysis](find-food-aim-probe.md)

The real tracks record head and body centroids. The simulator’s 32 trials yielded no first-patch events under the same minimum stop duration and start-distance band, with the antenna midpoint as the simulated position reference. Four of the five foot-contact horizontal misses started braking with the antenna midpoint already within 2.5 mm. The remaining miss had only 0.40 s below the stop speed threshold. Thus the real radial measurements give a target for future release behavior, and the five simulated misses give a separate diagnosis of mouth positioning. [Matched-selection check](../../docs/results/food-confirm-2026-11-30/stop-release-matched-selection.json)
