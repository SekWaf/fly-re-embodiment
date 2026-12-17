# Closed-loop leg-sensing pilot review fixes

The plan now requires positive replayed hook, club and touch drive for every seed and side in both legs-on arms. At each bearing, each class and side must also exceed matched legs-off spike counts in at least three of four seeds. The scorer replays the recorded body samples and checks the result against drive logged at the brain step. It audits claw drive, reports claw recruitment, and requires zero drive for every class in legs-off. A failed delivery gate withholds movement verdicts. Missing telemetry is invalid.

The matched odor contrast is `legs_on_active` minus `legs_on_blind`. The legs-off check uses positive exposure and DM1 activity in exposed windows on each antenna. Walking is horizontal thorax speed above 1 mm/s in a 20 ms window. DNa02 walking Hz uses spikes in those windows divided by total walking seconds. The plan pins both entry points, their shared runner and scorer, and the plan body before the pins section.

The 48-trial no-brain checks, scorer fixtures and nine leg encoder/body replay tests passed. Fixtures include silent drive, absent movement, silent afferents, swapped samples and counts, missing telemetry, nonzero legs-off drive, and missing legs-off odor exposure or receptor activity.

For seed 24204, left layout, the scored legs-off run and the committed `8bdfaba` baseline used identical settings for 0.2 s. I extracted the baseline source with `git archive` because HEAD already pointed to `8bdfaba`. After removing only `leg_spikes` and `leg_input`, all ten scored legs-off rows matched the baseline byte for byte. Every logged legs-off drive was zero. The legacy trace SHA-256 is `209c92b9628703379291349bdab9f438ecc3c6a8b826c585034980de5479cc44`.

The fresh 0.2 s missing-option and explicit-false traces also matched byte for byte. In the enabled run, replay agreed with the logged drive in all ten windows. Left/right spike counts were hook 37/57, claw 63/48, club 83/81, touch 932/699, DNa02 3/3, AN03A008 5/3 and AN04B003 0/0. All five launches used the shared slots with at least 31.55 GiB available. These single-seed checks cover instrumentation and trace equivalence. The 8 s queue was left unstarted and no commits were made.

[Scored-off comparison](../../leg-loop/review-checks/comparison.json) · [Option smoke comparison](../../leg-loop/review-checks/option-smoke/comparison.json) · [Pinned plan](../../../docs/tracks/leg-loop-PLAN.md)
