# Can the strength data that the brain scan lacks be obtained? (owner, 2026-12-15 16:37)

**Answer: the claim "it cannot be obtained" is FALSE in part.** Complete data (every contact, every cell) exists nowhere. For the goal circuit several direct recordings exist that our model does not use. Full tables: runs/brain-audit/lit/strength_direct.md, strength_indirect.md (two Codex Astra 6.2 searches); points below re-read by me in the papers or files.

1. Goal cells FC2 recorded together with the compass EPG and calibrated to the wind: Siliciano 2026 (Nature, PMC13558081), 6 flies. Clean air, walking upwind: FC2 and EPG aligned. Inside the smell: FC2 follows the CURRENT heading. After leaving the smell: FC2 turns toward the plume's edge several seconds before the fly does. Data: zenodo 20751812, FC2_imaging_26.zip 508.1 MB, CC-BY (needs the owner's yes).
   So "goal cells point upwind while smelling", which I proposed to teach, is contradicted by the recording.
2. Inputs to hDeltaK switched on one at a time in living flies: Lanz 2026 (Nature, PMC13830117): 65C03 cells incl. FB6A/D +2.55 +- 2.28 mV after light (n 15), ExR3 +2.14 +- 1.17 (n 8), PFG excites some and inhibits others (n 13), FB6M -4.01 +- 1.60 (n 5), FB5V -3.32 +- 3.02 (n 4).
   Same test in our four frozen practice brains (lanz_push.py, OBSERVATION, n = 4): FB6M, FB5V silence hDeltaK (right direction). FB6A/D silence it (WRONG direction), ExR3 and PFG do nothing (WRONG / missing).
   Cause: the model gives each cell one sign from its predicted fast chemical; serotonin, octopamine, peptide and "unclear" cells get 0. That drops 31% of the contacts onto hDeltaK, among them its largest input, PFG (18.9%), and ExR3 (8.3%) (dropped.py).
3. Measured chemicals for central-complex types (Wolff 2025, EASI-FISH): runs/brain-audit/out/chem_check.log.
4. Rest voltage and input resistance for PFNa, EPG, PEN1, PEN2 (Currier 2020, Table 1).
5. FC2 column -> goal scale (Mussells Pires 2024): stimulating columns half a cycle apart moves the chosen heading 166 +- 16 deg.
NOT FOUND anywhere: the individual strengths hDelta* / PFNp_b -> FC2, FC2 / hDelta* / Delta7 -> PFL3, PFL3 -> DNa02, PFNa -> hDelta, or a whole-brain strength map of the adult fly. Only new lab recordings could give those. A dead, scanned brain cannot give its own strengths back by any known method.

My mistake: source 2 was already in our notes of 2026-12-14 (lit/route_answer.md) as a usable target and I left it out of the fit; source 1 was listed there too and I judged the direction "not found".

## Independent check (Codex Astra 6.2 high, 17:09): PASS WITH CORRECTIONS. These override the text above
- FC2 follows current heading inside the smell and at first exit, then shifts toward the plume edge. That contradicts a FIXED upwind goal during smell in this task; it fits with flies walking upwind.
- Claim 2 is not "the same test" and not a proven wrong direction: our push was +40 Hz on 8 FB6A/D cells together, measured late, near the zero floor (hDeltaK -0.9 to -12.4 Hz); the fly line labels about 17 cells per side, and showed brief inhibition, then excitation during light, +2.55 +- 2.27 mV after it. What is certain from the model's construction: FB6A/D contacts can only inhibit there, and all 18 PFG and both ExR3 cells have zero output (7,737 of 25,290 contacts onto hDeltaK left out, 30.6%).
- The chemicals are transmitter-marker transcripts, not measured release. Tdc2 = tyramine for PFG, not octopamine (fixed in chem_check.py).
- "NOT FOUND anywhere / only new lab recordings" -> "the sources searched gave no measured individual strength for those connections and no complete adult-brain strength map".
- Consequence: the taught goal direction and the taught turning are both withdrawn as proposals. Next proposal: put the left-out connections back, use the Lanz and Siliciano recordings as targets.
