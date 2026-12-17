# Helper F (Sol 6.2 high, workspace-write): how would leg sensing plug into our body + brain loop? (design only)
Read runs/orchestra/r6/common.md first. Owner decision 2026-12-08 (D-FLY-7 A): add leg touch and position sensing
from the simulated legs to the brain's leg sensory cells. Do NOT change src/ now; this is a design survey.
1. Body side: in this project's closed loop (src/fly_reembodiment/foraging.py and whatever drives NeuroMechFly /
   flygym / MuJoCo; grep for joint, contact, observation, obs["joints"], contact_forces), what per-step data exist per
   leg: joint angles and velocities (which joints, units, sign conventions, esp. femur-tibia), contact forces /
   ground contact per tarsal segment, at what rate relative to brain steps. Show exact code locations.
2. Brain side: how existing body-driven sensory inputs are wired (e.g. tarsal sugar -> LgLG4/LgAG2 54 cells; smell
   ORNs; wind JO cells): the binding function, how rates become Poisson input, update interval, option flags and
   defaults (src/fly_reembodiment/brain/malecns.py, fast.py, foraging.py). Show code locations.
3. The held-still assay (scripts/still_fly_smell_sides.py, scripts/walkmode_run.py): the brain runs without the body.
   How would we replay recorded leg joint/contact traces into the brain there? Is there any saved closed-loop run with
   per-step joint angles/contacts we can replay (search runs/ for saved obs)? If not, how to record some cheaply.
4. Mapping from simulated leg to connectome cells: MaleCNS leg sensory cells have somaSide and entryNerve
   (ProLN/MesoLN/MetaLN = front/middle/hind leg nerves) - confirm how to tell which leg each cell belongs to.
Deliver runs/orchestra/r6/answer-F-body.md (<= 900 words): code locations, data available, a proposed off-by-default
option name and where the encoder would sit, and the replay plan. Exact file:line references.
