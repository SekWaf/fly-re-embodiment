# Helper C (Sol 6.2 high, workspace-write): female map check of the lopsided wind circuit (owner chose option F)
Read runs/orchestra/r6/common.md first, then docs/tracks/mirror-loop-trace.md (all sections) and
docs/tracks/flywire-sides-PLAN.md (Result).
Male-map finding: left-antenna wind switches on a recurrent posterior-slope loop (PS234_R, PS047_a/b_R, PS196_a/b_R,
PS261_R, PS099_b, WEDPN16_d_L, LAL156_a, LAL138) that drives left PS059 (inhibitor onto DNa02); its mirror never switches
on. Differences: one crossing link AMMC012 -> PS234/PS261 (male 232 vs 160 synapses, female CB0404 161 vs 159), and a
resting asymmetry PS322 -> PS019 -> PS059 (left cells busier at rest, weights alike).
Task (wiring + saved data only; no new simulations):
1. Map each male loop/brake cell type to the female map (FlyWire v783 in ~/.cache/fly-reembodiment/data/flywire-v783,
   loader fly_reembodiment.brain.antennal_lobe load_annotations/load_rows) using the male annotation column flywireType
   (malecns.annotations(Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0"))) and hemibrain_type; list
   matched / unmatched.
2. For every loop link and every PS322->PS019->PS059->DNa02 link: synapse counts left->right vs right->left (or same
   side L vs R) in both maps, side by side; flag links whose L/R ratio differs by > 30% in one map but not the other.
3. Female resting firing: from saved female held-still runs (runs/flywire-sides, runs/female-lean: find the counts
   files; wind is off there), report per-side spike counts at no smell for the matched cells, compared with the male
   resting numbers in mirror-loop-trace.md. Is the female's PS059/PS019/PS322 counterpart resting state balanced?
Deliver runs/orchestra/r6/answer-C-female.md (<= 900 words, tables, what it cannot show) plus scripts
scripts/female_loop_check*.py. Exact rerun commands.
