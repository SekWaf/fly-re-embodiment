# Helper B (Sol 6.2 high, workspace-write): what feeds DNa02 in our model, and what is silent that should not be?
Read runs/orchestra/r6/common.md first.
Context: in a real walking fly DNa02 fires ~20 Hz (both sides; ~1 Hz standing). In our held-still model DNa02 sits
near silence unless driven (walking-mode option `dn_drive_types` is a hand-set stand-in the owner has NOT approved).
Task (analysis only, no long simulations; write scripts under scripts/ named dna02_input_audit_*.py):
1. Upstream of DNa02 (both sides) in the model graph (scripts/lean_audit_inputs.py model_graph, or
   fly_reembodiment.brain.malecns): list presynaptic partners by type, class/superclass (annotations columns:
   superclass, class, type, flywireType), sign, synapse weight; group into: ascending neurons (from the ventral nerve
   cord), central complex outputs (PFL*), LAL/lateral accessory lobe cells, other descending neurons, sensory, other.
   Do the same two synapses back for the top contributors (weighted by product).
2. Does our brain model include the ventral nerve cord (VNC) cells and leg sensory neurons? Check
   malecns.model()/the dataset filter: which superclasses are present, how many ascending neurons, leg sensory neurons,
   VNC interneurons, and are any of them driven by the simulated body (grep src/ for proprioception / leg sensory input).
3. Using saved spike counts (runs/walkmode-groups/w1,w2 all_counts.npz + trials.json, arm "off"; these runs include a
   hand-set DNa02 drive, so exclude DNa02 itself) and runs/walkmode-silence, report the resting firing of each upstream
   group. Which major excitatory inputs to DNa02 are silent (< 0.5 Hz) in the model?
Deliver runs/orchestra/r6/answer-B-inputs.md (<= 900 words, tables) plus the scripts. Report exact commands to rerun.
