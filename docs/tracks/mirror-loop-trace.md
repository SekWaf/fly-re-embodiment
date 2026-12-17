# Why the mirrored right antenna does not reach PS059 (observation, not a test)

2026-12-08 07:30 PT. Saved spike counts of runs/walkmode-mirror (unreadable run; seeds 157-168, held still, walking
mode, food smell) plus the mirrored model graph; no new simulation. Scripts: scripts/ps059_path_trace.py (wiring),
scripts/ps059_input_change.py and scripts/mirror_backtrace.py (input change = weight x spike change, per sender).
Compares left cells under left-antenna E wind (E_left) with their right twins under the mirrored right copies (E_right).

## Wiring alone (two steps from the antenna)
Two-step weight from the E wind cells to PS059 on the same side: left 52,854, mirrored right 52,829 (traced right
27,758). Same middle cells on both sides (pIP1, DNp19). Wiring two steps out does not show the gap.

## What drives each PS059 (spike changes x weights)
- Left PS059 under E_left: +58.6 spikes; its largest extra drive is PS196_a on the OTHER side (+10,634).
- Right PS059 under mirrored E_right: -21.3 spikes; the mirrored partner (left PS196_a) does not fire (-1.1 vs +34.8).
  Weights match (306 vs 331).

## Walking back (scripts/mirror_backtrace.py)
Every step back links cells whose weights are roughly mirror-symmetric (within ~10-30%) but whose FIRING differs:
PS196_a <- PS047_a/b <- PS234, PS261 (with PS099_b, PS196_b, PS292, CB3746, LAL156_a, WEDPN16_d, LAL138 in the same
web). These cells excite each other across the midline: a recurrent loop in the posterior slope. Per seed, under
E_left the loop switches on in 12/12 seeds (e.g. right PS196_a 39-67 spikes vs wind off 4-56); under the mirrored
copies in 0/12. The first relay (AMMC012: 134-175 vs 111-183 spikes) fires alike on both sides.

## Entry point
scripts/mirror_backtrace.py --entry: among senders that fire alike under both arms (within 30%), the largest drive
differences onto loop cells all come from AMMC012 (an antenna first-relay type; 152 vs 154 extra spikes) crossing the
midline: AMMC012 left -> PS234 right weight 109 vs right -> left 62; AMMC012 -> PS261 across 123 vs 98. Summed
crossing drive into these two loop cells: E_left 35,341 vs mirrored E_right 24,653 (70%). Same-side AMMC012 -> PS261
is the other way (2 vs 10) but small. Reading (hypothesis, untested): the loop switches on only above a threshold, and
the left crossing input clears it while the right one, ~30% weaker, does not. Whether 109 vs 62 is a real left/right
difference or a tracing difference is not known.

## Cannot show
Causes (no isolating arm; rule 3); whether the loop exists or behaves like this in a real fly; anything in a walking
fly; other seeds, gains or smell levels. Loop cell names were not found in the female map's annotations, so the
female cross-check could not be done by name.

## The opposite (excitatory) route onto left DNa02 (scripts/dna02_hidden_route.py; saved walkmode-silence counts)
Input change onto left DNa02 = weight x spike change, E_left minus wind off, seeds 145-156, model without the mirror.
Intact: -41,134 (PS059_L alone -24,093; GNG562_L -8,876; positive mainly DNa11_L +7,653, DNae005_L, DNa03_L).
Left PS059 silenced: +11,925; excitatory senders grow, mostly other left descending cells: DNa11_L +16,557,
DNg75_L +14,054 (from +1,125), DNa06_L +8,926, PS018_a_L +6,932, DNae005_L +6,715, DNae007_L +5,444; inhibition from
GNG562_L doubles (-17,556). So the wind also excites a group of left descending cells that feed left DNa02; PS059
normally outweighs them. Observation only: which of these carry the turn, and whether PS059 also damps them, is untested.

## Why left PS059 rests higher (2026-12-08 10:00 PT; scripts/ps059_rest_inputs.py PS059 / PS019; observation)
Resting input (weight x wind-off spikes, walkmode-entry off|as_is) to PS059 L 42,969 vs R 18,138; largest part
same-side PS019 (16,014 vs 1,927; weights alike). PS019 L fires at rest, R hardly (45.9 vs 5.8 spikes per 4 s, 2 cells
summed). Right PS019 is held down by the left PS322 (resting input -13,394 vs -1,475 on the left); PS322 -> PS019 across
the midline weights are alike (602 vs 553), but left PS322 fires at rest and right hardly (22.2 vs 2.7; walkmode-groups
11.2 vs 1.1). Each step back finds alike weights and a left-busier resting cell: a left-biased resting state of this
region, matching the male map's known left lean (docs/tracks/lateral-signal-trace.md, 2026-12-05 onward), not a single
wiring gap. Not traced further; same seeds and graph throughout, descriptive only.

## Female map cross-check of the crossing link (2026-12-08 10:20 PT; FlyWire v783, wiring only, synapse counts)
Male AMMC012 is annotated flywireType CB0404 (one cell per side in both maps). Crossing links, left -> right vs right
-> left: female CB0404 -> PS234 82 vs 97, -> PS261 79 vs 62 (sum 161 vs 159, balanced); male AMMC012 -> PS234 109 vs
62, -> PS261 123 vs 98 (sum 232 vs 160). Female PS019 -> PS059 same side 464 / 539 and PS059 -> DNa02 -220 / -290 are
also near-balanced. PS322 has no female name match. One animal per map, so individual variation is unknown; the male
link difference is not seen in the female map. Observation only.

Clock correction (2026-12-08 09:30 PT, real clock): times written in this file after about 07:30 ran ahead of the real clock by up to ~1.3 h. Authoritative times are the git commit times (plan committed 07:49/07:52, run 07:53-09:16, result committed 09:19); the order plan -> review -> run -> result is unchanged.
