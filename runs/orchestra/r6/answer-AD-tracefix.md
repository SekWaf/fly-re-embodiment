# AD — Smell-by-Roadrunner pre-run fixes

1. The plan quotes AC’s replacements above the pins and strikes the superseded wording. `score.py` limits PASS to the whole-type intervention, reports paired S and D changes and flags reversal of the mean interaction. It uses `numeric_passes_without_registered_warnings` and labels M2 relay signs descriptive.
2. `score.py` requires the registered pooled odor sign count and paired mean > sample SD. `run.py` records DM1 and VA2 separately by side. The scorer shows those counts and Roadrunner counts by odor condition, with matched silencing changes.
3. `score.py` reports paired `I_none`, `I_k` and `Delta_k` by command ID with mean, sample SD and n. The threshold uses the four-cell mean.
4. The plan requires independent review after scoring. `run.py` and the `queue.sh` comment use 18.0 GiB.

All seven scorer tests, the mock queue, Ruff and Bash syntax checks passed. The unchanged-D fixture passed numerically with ΔD = 0 and ΔS = −4, and appears in the numeric list. The receptor split reconstructed the archived seed-211 totals. No registered trials, new simulations, source edits or commits.

**New SHA-256 pins** (all seven plan pins verified)

- Plan prefix `ec8885185e0d39d6e17fbe3f67279ce2b8899775fc1f9e8552b30d4560c98b1f`
- `run.py` `2d6048627286554694cdbec86ef1a6da92677cebd37cca82e63d1020786a99eb`
- `score.py` `48c951d9b3b28658118b3e5b06b9f06061b2b550daec8dad0353d8bbb801cde9`
- `queue.sh` `e2d3cb611105c17a675ae17ecf904deaab8b4d359c66fd67b4db7d2bf62c37bb`
- `fixtures/test_score.py` `db55dd63d458cad4b7f21233d6fcf9fba57fceb47ffdf67ed6c7f59ea104b100`
