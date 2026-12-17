You are advising a project that runs a whole adult-fly connectome model (MaleCNS v1.0, rate model) in a walking body. READ-ONLY. Use web search; open the papers, do not answer from abstracts alone. Read first: runs/brain-audit/lit/route_answer.md (what we already collected) and docs/tracks/left-out-connections-PLAN.md.

QUESTION: a walking adult Drosophila facing 45-135 deg off the wind (or with the wind behind) is hit by attractive odour (vinegar) in wind. Within about a second it turns into the wind. WHICH CELLS START THAT TURN?
Known so far: goal cells FC2 follow the current heading in odour (Siliciano 2026); the hDeltaK-PFG ring stores the current heading when odour arrives (Lanz 2026). So these look like they keep a heading, not compute the turn. Our model's smell-caused turn is about 1-2 deg/s and should be >= 8.

For each candidate route give: the cell types in order, what experiment shows it is needed (silencing: does the upwind turn at ODOUR ONSET disappear, or only later tracking?) or sufficient (activation drives an upwind turn from ANY starting direction), n, effect size with the paper's own number and figure, species/sex/walking or flying, and what is NOT shown. Candidates to check, plus any you find, including 2024-2026 papers and preprints:
 1. wind-side signals without the compass: APN / WPN / WLL / LAL138 -> LAL -> DNa02/DNa01/DNa03/DNb05 etc. Does an upwind turn at odour onset survive silencing of EPG, PFN, FC2, PFL3?
 2. PFNa/PFNp/PFNm -> hDeltaC/hDeltaA... -> PFL3, odour gating by FB5AB / other FB tangentials / hDeltaC
 3. UpWiNs, MBON-alpha3, alpha'3, alpha'1 etc (mushroom body output) and lateral horn cells -> FB or LAL
 4. left-right odour difference or odour motion between antennae -> DNa02 (Rayshubskiy 2025; Kadakia 2022; Taisz 2023)
 5. LAL013, LAL171/172 and other LAL types gated by odour; DNp/DNg types driven by odour + wind
Also: measured time course and size of the turn rate at odour onset from off-wind headings in WALKING flies (deg/s or deg in the first 1-2 s, n), so our >= 8 deg/s target can be checked.

ANSWER FORMAT (plain words, under 900 words, no tables wider than 4 columns): (a) best-supported answer and how sure, (b) ranked routes with evidence, (c) the single most informative test we can run in the model next: which cells to hold, what result would show the route is broken in our model, (d) what is NOT FOUND. Quote numbers only with figure/table. Mark anything inferred as INFERRED.
