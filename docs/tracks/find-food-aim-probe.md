# Mouth reach and body movement after foot contact

2026-12-01. Exploratory follow-up to the [32-trial food test](find-food-real-confirm-PLAN.md).

The existing controller could bring the mouth onto sugar in a recorded miss after an imposed turn and stop. With the brain running, that approach produced one verified feeding interval in seed 1605. In the separate articulated-body comparison, mouth aiming alone brought the first touch forward in seed 1605 and both arms finished without a verified meal.

## The original release commands

The sugar centre was 59° to 111° left of the thorax heading at the first brake release in all five with-odor trials where a foot touched sugar and the mouth stayed outside. I measured the initial direction from the pose at the release instant and aligned the applied drives to the 20 ms intervals they controlled.

Over the first 0.24 s, seeds 1602 and 1603 kept commanding a left turn. Their thoraxes moved 0.14 and 0.28 mm toward sugar, and the patch bearing moved farther to the left as the bodies translated. Seed 1605 commanded a right turn in 11 of 12 intervals and yawed 6.3° right. The other two seeds split their commands evenly between left and right. After one second, four thoraxes were farther from the sugar and one was 0.04 mm closer. The original report used samples one step later, which put that fifth seed 0.03 mm farther. [Release poses and drive measurements](../results/food-confirm-2026-11-30/release-drive.json)

## The mouth's reach at the recorded pose

At 6.06 s in seed 1605, the labellum was 0.715 mm outside the sugar edge. I copied the saved pose into the articulated model, kept the legs and proboscis extension fixed, and swept the existing allowed head and mouth yaw ranges with pitch at zero, as commanded by the current aiming rule. The neutral angles reproduced the original tip position. [Replay close-up](../results/food-confirm-2026-11-30/real151605-miss.png) · [Reach measurements](../results/food-confirm-2026-11-30/pose-reach.json)

| Motion allowed | Smallest remaining edge gap |
| --- | ---: |
| As recorded | 0.715 mm |
| Head and mouth yaw | 0.521 mm |
| Ideal yaw about the original thorax, with aim neutral | 0.185 mm |
| Ideal thorax yaw plus head and mouth yaw | 0.154 mm |

These are geometric limits for this pose with the tip within 0.06 mm of the floor. The fly would need to translate or change posture to close the remaining gap.

## Body movement from the release pose

The first check used the exact pose, joint velocities estimated from neighbouring saved frames, and a fresh FlyGym gait controller. Each drive schedule kept the lowering command active and the proboscis fully extended. In one second, commanding a left turn with zero left drive and 0.43 right drive moved the thorax 0.76 mm toward the patch and turned it 59°. The mouth stayed at least 0.126 mm outside at feeding height. Straight drive moved the thorax 2.99 mm away. [Fresh-gait measurements](../results/food-confirm-2026-11-30/body-probe.json)

The second check replayed the original trial to 6.06 s and branched from the full MuJoCo state with the original gait controller. The reconstructed joint positions exactly matched the saved release pose. Restoring that state and resuming the baseline reproduced the recorded thorax positions through 7.06 s. The eight drive schedules kept the lowering and extension commands fixed and bypassed the brain's motor output. [Original-gait measurements and 20 ms samples](../results/food-confirm-2026-11-30/gait-probe.json)

| Drive condition | Thorax movement toward sugar | Longest tip contact |
| --- | ---: | ---: |
| Zero drive for 1 s | 0.004 mm | 0 s |
| Straight for 1 s | −3.049 mm | 0 s |
| Right turn for 1 s | −1.735 mm | 0 s |
| Left turn for 0.50 s, then straight for 0.50 s | −0.345 mm | 0 s |
| Left turn for 1 s | 1.214 mm | 0.04 s |
| Left turn for 0.76 s, then zero drive for 0.50 s | 1.001 mm | 0.46 s |
| Left turn for 1.00 s, then zero drive for 0.50 s | 1.263 mm | 0.46 s |
| Left turn for 1.24 s, then zero drive for 0.50 s | 1.363 mm | 0.52 s |

With the original gait state, the mouth first touched 0.66 s after the imposed left turn began. Ongoing turning gave intermittent contact. Stopping after each of the three tested turn durations sustained at least 20 consecutive samples inside the 1.5 mm patch and within 0.06 mm of the floor. These are geometric contact intervals from a motor test on one selected pose.

## Feeding circuit during imposed contact

I replayed seed 1605 with the normal brain, sugar sensing, and feeding readout enabled. From 6.06 s I imposed the shortest tested schedule that held 20 consecutive contact samples. The fly turned left for 0.76 s and stopped for 0.50 s while the probe held the lowering command and proboscis extension. The run returned to the normal motor commands at 7.32 s and ended at 7.82 s. The release trajectory and the body-only contact geometry were the controls for this single intervention.

The first 303 samples matched the original trajectory, heading, motor drive, and brake state. The imposed motion reproduced the body-only tip and thorax distances and tip height to numerical precision. The mouth first touched at 6.72 s, the feeding readout switched on at 6.94 s, and eating began at 6.96 s. All 20 feeding samples through 7.34 s met the registered contact criterion. The last two were recorded after normal motor commands resumed. The longest continuous touch in this trial was 0.48 s. This establishes that the existing feeding circuit can complete a meal in this seed after the body is guided into position. The 32-trial result still measures spontaneous food seeking. [Contact samples and feeding readout](../results/food-confirm-2026-11-30/feeding-probe.json)

## Paired mouth-aim reruns

I chose two original misses with foot contact. Seed 1603 had come within 0.14 mm of the edge, and seed 1605 was a representative miss near the group's 0.69 mm median. Both arms ran for eight simulated seconds with the same articulated body and the original real15 settings. The aiming arm used the existing foot-driven commands with a 0.5 s hold. In the neutral arm, the same rule ran and its commanded yaw angles were set to zero. The meal criterion remained all 20 samples of the 0.4 s feeding interval.

| Seed | First foot on sugar | Neutral first touch | Aiming first touch | Longest touch in either arm | Verified meals |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1603 | None | None | None | 0 s | 0 |
| 1605 | 3.26 s in both arms | 5.96 s | 5.80 s | 0.02 s | 0 |

The articulated neutral body diverged from the original path before foot contact in both seeds, first exceeding 1 µm of body-position difference at 0.08 s in seed 1603 and 0.02 s in seed 1605. In seed 1605 the two articulated arms matched to within 1 µm through first foot contact, then diverged at 3.62 s after aiming began. Aiming advanced the first touch in that matched approach by 0.16 s. Both touches lasted one sample. Seed 1603 did not trigger aiming. This comparison applies to the two selected seeds with the articulated body. [Paired outcomes and geometry](../results/food-confirm-2026-11-30/aim-probe-summary.json)
