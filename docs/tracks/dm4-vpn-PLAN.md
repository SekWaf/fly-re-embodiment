# Does the lopsided DM4 inhibitory relay cause the remaining left lean? (MaleCNS), plan

Written 2026-12-06 01:22 PT before any run, under the owner's unbiased-test rules (AGENTS.md).

## Background
With the mirrored right CB0683 (owner-approved), one-sided smell now reaches the matching turn
cell, but equal smell still drives only the left DNa02 (5.31 vs 0.25 spikes;
`mirrored-cb0683-PLAN.md`). The outside audit's second lead: the DM4 inhibitory relay cells
(DM4_vPN) get 1 receptor synapse on the left vs 64 on the right in MaleCNS (FlyWire: about 1-2 on
each side). DM4 also gets the largest measured hunger gain (x2.2).

## Question (diagnostic only; no model change)
With the mirrored model, if both DM4_vPN cells are switched off (symmetric), does equal smell stop
favouring the left turn cell?

## Arms
Mirrored model (default settings), level 0.17, seeds 1-16, 2 s, arms none/left/right/both,
DM4_vPN switched off on both sides. Compared with the mirrored run of 01:15 PT
(`runs/mirror-cb0683/mirrored`), same seeds and settings (different session; noted).

## Pass rules, fixed now
1. Input arrives: DM1/VA2 relay firing within 20% of the mirrored run in every arm.
2. Lean gone: with equal smell, |left - right DNa02| ("both" minus "none") under 2 SE of zero or
   under one third of the mirrored run's lean (5.50).
3. Side-following kept: left-only left response and right-only right response each above 2 SE.
Against: rule 2 fails.

## What it cannot show
Switching off is a diagnostic; the faithful change (if it matters) needs an owner decision.
Other one-sided differences remain. Held-still fly, constant smell.

## Result (02:08 PT)
Replicate identical. DNa02 left/right: none 0.12/0.56; left only 6.81/0.00; right only 0.12/3.06;
both 5.56/0.19. Lean 5.81 (SE 0.53) vs 5.50 in the mirrored run: rule 2 FAILS, the lean stays.
Rule 1 passes (all relay counts within 1%), rule 3 passes (left 6.69, right 2.50 responses, each
> 2 SE). The DM4 inhibitory relay does not cause the remaining left lean.
