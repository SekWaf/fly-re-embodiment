# Female map resting left lean: where it starts (observation, not a test)

2026-12-07 23:00 PT. Owner away ("continue working and don't stop"). Follows docs/tracks/flywire-sides-PLAN.md Result.
Script: scripts/female_lean_trace.py (reads saved counts only; no new brain runs). Outputs: runs/female-lean/.

Method: the "none" arm of runs/flywire-sides/level-0.044 (16 seeds, 2 s, only the 8 Hz smell-receptor resting drive).
For each cell, mean spikes; for each input connection, drive = presynaptic spikes x synapses x sign (+ excitatory,
- inhibitory). Walk upstream from the turn cell DNa02, left vs right, following the largest left/right difference.

## Chain (FlyWire v783, mean spikes in 2 s, left / right)
- DNa02 51.2 / 32.8 <- DNae005 (excitatory; drive 10,057 / 6,045)
- DNae005 51.3 / 25.2 <- CB0316 (drive 14,351 / 5,808)
- CB0316 51.4 / 25.2: its excitatory input from AL-AST1 is nearly equal (16,726 / 15,503; 73 / 73 synapses), but the
  right CB0316 is inhibited more, chiefly by the LEFT CB0492 (crossing inhibitor; -3,587 onto right, 0 onto left)
- CB0492 32.3 / 0.0: driven by AL-AST1 on its own side, with 63 synapses on the left vs 33 on the right; the right
  one never reaches threshold, so only the left one inhibits across.
- AL-AST1 229 / 212 (antennal-lobe output cell driven by antennal-lobe local cells at rest).

So the lean starts at one wiring difference, AL-AST1 -> CB0492, 63 vs 33 synapses (single cells each side), which the
firing threshold turns into all-or-none (left CB0492 fires, right silent) and a crossing inhibitor then turns into a
left lean of the whole chain down to DNa02. Other links in the chain are roughly balanced (CB0316->DNae005 279/230;
DNae005->DNa02 196/240; vLN25->CB0492 34/33; CB0492->CB0316 crossing 111/126).

## Cannot show
- Whether 63 vs 33 is real biology of this one female fly or a tracing difference.
- Causation: this is a reading of correlated activity and wiring; a held-still test that changes only this link
  (e.g. mirrored, owner-approved mirror rule) would be needed to confirm (rule 3).
- Whether this chain matters for smell steering in a walking fly.

## Male map comparison (MaleCNS v1.0, same links, synapses left / right; runs/female-lean/male_counts.txt)
- AL-AST1 -> CB0492: 141 / 94 (female 63 / 33). Left-heavy in both animals (male has 1 left, 2 right AL-AST1).
- CB0492 -> CB0316 (crossing): L->R 56, R->L 106 (female 111 / 126).
- CB0316 -> DNae005 374 / 356; DNae005 -> DNa02 293 / 255; AL-AST1 -> CB0316 64 / 73; vLN25 -> CB0492 65 / 57.
- In the male model this chain is silent at rest (male DNa02 ~0.2 spikes / 2 s with no smell), so the same left-heavy
  link does not show as a resting lean there. Both maps being left-heavy at AL-AST1 -> CB0492 makes a pure tracing
  accident less likely but two animals cannot settle it (UNVERIFIED either way).
