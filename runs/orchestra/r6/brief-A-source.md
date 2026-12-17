# Helper A (Astra 6.2 high, web search on, read-only): where does the walking fly's turn-cell firing come from?
Read runs/orchestra/r6/common.md first.
Owner, 2026-12-08, on making the model's steering cells (DNa02, also DNa01) fire at the walking rate (~20 Hz in a
walking fly, ~1 Hz standing, docs/tracks/dna02-measured-rates.md): "Identify where that firing source comes from in
reality. Then apply the rule on whether it count as cheating or legitimate."
Task: from the literature (search the web; read papers, not only abstracts, where open), answer:
1. What drives DNa02 / DNa01 activity during walking in real Drosophila? Candidates to check (not exhaustive):
   walking-state / locomotor feedback from the ventral nerve cord via ascending neurons (e.g. Chen et al. 2023 Nat
   Neurosci "Ascending neurons convey behavioral state..."; Fujiwara/Cruz? Bidaye?), leg proprioception
   (chordotonal, campaniform sensilla) and efference copy; central complex output (PFL3/PFL2 -> DNa02; Rayshubskiy
   et al. 2020/2024/2025; Westeinde et al. 2024; Feng et al. 2024?); lateral accessory lobe circuits; neuromodulators
   during walking (octopamine: Suver et al. 2012 for flight, others for walking; dopamine); walk-initiation cells
   (BPN/Bolt, Bidaye et al. 2020); intrinsic/pacemaker properties. For each: evidence (paper, method, figure), how
   strong, and the measured rates or effect sizes.
2. Is DNa02's walking-rate firing mainly (a) caused by walking itself (sensory feedback/ascending state signals - would
   be absent in a fly held still), (b) a brain-internal state that precedes walking, (c) neuromodulatory, or (d) unknown?
   What happens to DNa02 in a fly that is fixed and not walking (e.g. on a ball but stopped)?
3. Apply the owner's rules (common.md) to each source: LEGITIMATE (a real sense input we can model from the simulated
   body, a measured real chemical, or measured resting firing of real cells), or CHEATING (no real source; a push).
   Say exactly what the model would need for each legitimate source (which cells, which input, which measured number)
   and whether the MaleCNS map (which includes the ventral nerve cord) contains those cells and connections - you may
   grep the local annotations (malecns.annotations, runs/brain-feeding/native-controller-pilot/malecns-v1.0) read-only.
Deliver runs/orchestra/r6/answer-A-source.md: <= 1200 words, sections 1-3, a ranked table of sources (source, evidence,
measured number, legit/cheating, what to build), and a final "recommended route" paragraph. Mark unverified items.
