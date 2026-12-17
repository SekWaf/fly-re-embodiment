# AH speed-anchor pre-run fixes

1. `score.py` counts spikes only in windows with positive replayed leg drive for the three-of-four gate. Whole-trial counts remain descriptive.
2. `score.py` replays the four command-cell counts through the native decoder and checks the filtered rate, mapped request, neural forward command, decided drives and next-window applied drives. No-yaw requires zero turn and the reconstructed request on both sides.
3. `score.py` reports saturation fractions and Roadrunner bearing means by seed with sample SD. The 16-trial Roadrunner gate still applies.
4. The plan quotes AG’s replacements and strikes through the superseded text. `score.py` reports signed active progress across seed blocks, interprets PASS through the yaw and progress contrasts, and requires frame-verified sugar contact plus a contemporaneous neural feeding command for a meal.
5. `walk.py` requires the canonical anchor and verifies it against the plan copy and pin. `score.py` returns FAIL/UNREADABLE for valid nonzero blind exposure and INVALID for malformed, missing or mismatched data.

All seven speed-anchor tests passed via `queue_runner.py --check`, including the new fixtures. The inherited steering-pilot and leg-loop fixtures passed. The saved active, blind and no-yaw 0.2 s SMOKE traces passed replay, ten windows each. The required fields were already present. Zero new simulations, registered runs, commits or `src/` edits.

| SHA-256 | Digest |
|---|---|
| Plan body pin | `0ad7220243977dca6f829a6059a4fa04f8ab8ac969b4d2c8e0eff1bcfaa54131` |
| Full plan | `dc91051cf07d8ff56420045efe971abb9698f651a51cd1f8c77f7065854b864d` |
| `score.py` | `fdbc9cf74304db3f4e9995fe1dcedf7f32180945458fd25047b1fdb93ddac3ab` |
| `test_speed_anchor.py` | `0a56fe2eb74572fc8f69e6dc2c1e023e02ae8bf5052a280be83cacf0a3758ef1` |
| `walk.py` | `8a88433a553c07ab204b7803735eb508b7695d7ae9a77a84bf51f6540d18932b` |
