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
