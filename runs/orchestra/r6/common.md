# Common rules for every helper (orchestrator: Claude; advisor: Astra 6.2 high) - 2026-12-08
Project: C:\My Projects (AW)\fly-re-embodiment - a simulated fruit fly whose body is driven by a connectome brain
(MaleCNS v1.0, leaky integrate-and-fire, src/fly_reembodiment/brain/fast.py + malecns.py). Python:
`PYTHONPATH=src .venv/Scripts/python.exe` (Git Bash). Read AGENTS.md ("Unbiased tests") first.
Owner's goal: a hungry fly finds food by smell and wind and decides to eat it. Success = senses reach the brain as in a
real fly, and the brain's own descending cells give the orders. Owner rules (verbatim where quoted):
- "if brain can't produce them, it means you still haven't reproduced reality in the simulation. You should fix rather
  than inventing." Missing behaviour = missing real mechanism (body part, sense input, neuromodulation, VNC).
- Internal state only as real chemical signals with measured effects; "anything caused by chemicals that exist when a
  real fly is in reality are not made up". Never a hand-set push into brain cells with no real source.
- Where real neurons fire at rest, model neurons may get resting firing at measured rates ("do what reality does");
  unmeasured relay cells may borrow rates from measured cells of the same order on that path, labelled "borrowed".
- Edge numbers (sense rates in, motor conversion out) measured or owner-approved, labelled; never tuned until it works.
Hard limits: do NOT change model defaults or anything under src/; do NOT git commit/push/branch; do NOT delete files you
did not create; nothing may open a window; no brain simulation longer than a 0.2 s smoke unless your brief says so,
and only if free RAM >= 18 GB
(`powershell.exe -NoProfile -Command "[math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB,1)"`).
Never print secrets. Mark any real-world fact you did not read in a source as UNVERIFIED; cite papers with year and,
where possible, figure/section. Write plain, concrete English. Put your deliverable at the path your brief names.
Key recent results (read for context): docs/tracks/mirror-loop-trace.md, docs/tracks/walkmode-entry-PLAN.md (Result),
docs/tracks/walkmode-smellgate-PLAN.md (Result), docs/tracks/dna02-measured-rates.md, .agent/DECISIONS.md (D-FLY-5, D-FLY-6).
