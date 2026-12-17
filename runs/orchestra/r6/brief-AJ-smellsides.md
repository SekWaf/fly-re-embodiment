# Helper AJ (Astra 6.2 high, read-only): independent check of a wiring audit (smell cells per antenna)

Read runs/orchestra/r6/common.md and AGENTS.md ("Unbiased tests") first. You did not do this audit.

Context: in the walking food test (docs/tracks/speed-anchor-walk-PLAN.md Result), the right antenna's smell receptor
cells (ORNs) fired ~49% more than the left's whatever the food side. The orchestrator audited the wiring
(scripts/smell_sides_audit.py -> runs/smell-sides/audit.json) and claims:
1. In MaleCNS v1.0 (runs/brain-feeding/native-controller-pilot/malecns-v1.0, rootSide column) there are 883 left,
   1343 right and 409 side-unknown ORNs. The simulation (src/fly_reembodiment/orn.py OrnSense; side from
   src/fly_reembodiment/brain/malecns.py annotations()) drives and rests only left/right ORNs, so the 409 are silent.
2. The 409 unsided ORNs are right-antenna fragments: their outputs onto antennal-lobe projection neurons split
   30/70 left/right soma side, the same as right ORNs (30/70) and opposite to left ORNs (64/36); median 274 output
   synapses per cell vs 775 (L) / 859 (R); 371 are "RT Hard to trace".
3. So the male map's left antenna is under-traced: right/left ORN output synapses 1.63 overall, 1.41 weighted by each
   type's response to apple-cider vinegar (configs/circuits/orn_responses_acv_v783.json via orn.type_responses).
4. The female map (FlyWire v783, ~/.cache/fly-reembodiment/data) is balanced: 1116 left / 1132 right ORNs, R/L 1.01
   overall, 0.99 vinegar-weighted.
5. Therefore the ~49% excess in the walking test comes from the map, not from the code or the odor.

Do (read-only; write your own short script, do not import the audit script):
- Recompute 1-4 from the raw files. Report any mismatch.
- Check claim 2's logic: is PN-side split a sound way to assign an antenna (ORNs project bilaterally)? Any better
  evidence in the annotations (entryNerve, somaLocation, instance names, synapse positions if available)?
- Check claim 5 against the walking traces (runs/speed-anchor/results/walk/*/trace.jsonl orn_spikes, 8 Hz resting
  rate, cell counts): does cell count alone explain the 49%?
- Check whether real flies have ~equal ORN numbers per antenna (cite; mark UNVERIFIED if you cannot look it up).
- Say what this audit cannot show (e.g. whether the imbalance causes the failed steering).

Output as FINAL message: verdict per claim (confirmed / wrong / unsure, with numbers), then a <=200-word plain-English
summary a non-programmer could read. Do not edit files.
