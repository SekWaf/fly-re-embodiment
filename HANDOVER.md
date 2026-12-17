# Handover: picking up the "brain finds food" work

Written 2026-12-17 by the previous worker (Claude Opus 5.5). Read `REVIEW.md` first: it holds the status, the reading order and the open questions. This file covers how to get the work running, which rules to follow, and where the work stopped.

## Where it stopped
- **Done:** senses reach the brain (96/96 walks). The legs follow the brain's descending orders within about 10%. Four practice brains pass every recording in the frozen gate.
- **Not done:** the vinegar-caused turn into the wind is about 0 deg/s; the pass line is 8 deg/s. Five suspected causes were each tested and failed to restore it (see `REVIEW.md`). The cause is not established.
- **Blocked:** the step where smell is combined with the wind's side. No real-fly recording of the cells that could do this was found (`runs/brain-audit/lit/taught/answer.md`, a helper's search; its links were not re-read). Under the project rule, a repair with no measured value behind it is not allowed.
- **Open owner decision:**
  - (a) keep measured-only and wait for a lead (a missed study, or a flaw in our framing), or
  - (b) allow one clearly labelled stand-in for this single step.
  - Do not choose for the owner.
- **Paused:** fresh fits of held-out brains 41-48. These are the sealed final test, so do not use them for development. Resume: `bash runs/brain-audit/fresh_fit5.sh runs/brain-audit/out/v11/go.txt`.

## Rules (from the project's AGENTS.md and the owner)
- **Realism:** real-fly mechanisms only. A missing behaviour means a missing real mechanism. Repairs use measured values only.
  - Only two stand-ins are approved: the search after losing a smell, and a targeted background.
- **Unbiased tests (all nine rules in AGENTS.md):**
  - Change one factor at a time.
  - Include a control arm and a mirrored arm.
  - Show the input actually arrives.
  - Write a PLAN file in `docs/tracks/` before the run.
  - Use at least 4 matched pairs and report the spread.
  - State what the test cannot show.
  - Get one independent check at the end of each task.
  - Anything else is labelled "observation, not a test".
- **Frozen files:** do not edit files listed in `runs/brain-audit/FROZEN.sha256`, and never loosen a frozen pass rule.
- **Machine limits:** no job may use more than half of the computer's GPU, CPU or RAM. Graphics-card jobs go through the heat guard (`card.sh`). Run one brain job at a time.

## Setup (Windows; paths are what the scripts expect)
1. **Clone and install:** clone this branch, then install `uv sync --frozen` into `.venv`. Brain scripts also need PyTorch with CUDA in a second environment, `.venv-gpu`.
   - `runs/astra63/runtime.py` looks for `.venv-gpu` three folders above the working folder, because the original was a git worktree under `.claude/worktrees/astra63`.
   - Either use the same layout, or edit that one line (`ROOT.parents[2]`).
2. **Get the wiring map:** download the MaleCNS v1.0 flat connectome (3 files, hashes in `src/fly_reembodiment/brain/malecns.py`, source `SOURCE` in the same file) into `runs/brain-feeding/native-controller-pilot/malecns-v1.0/`.
   - The first run builds `runs/new-approach/W_left_orns+even.npz` and its table.
3. **Run from the repository root.** The scripts read relative paths.
4. **Brain weights:**
   - Included: parents `runs/rate-fit/results_v4/seed31-34.pt`, fitted `runs/brain-audit/fit5/seed31-34.pt`, and the frozen practice brains `runs/brain-audit/out/Q31-34.pt`.
   - Also included: the taught (non-realistic) brains `runs/astra63/dev3/ja31-34.pt`.
   - Not included: other intermediate brains. They are rebuilt by `runs/brain-audit/recipe6.sh`.
5. **Held-still smell x wind replay:** run it, then score it.
   - Run: `BRAIN_DEVICE=cpu .venv-gpu/Scripts/python.exe runs/brain-audit/with_ring.py runs/brain-audit/sw_trace.py runs/brain-audit/out/Q31.pt` (CPU is slow but needs no card; on a card use `bash runs/brain-audit/card.sh LABEL runs/brain-audit/with_ring.py ...`).
   - Score: `runs/brain-audit/sw_read.py Q31 Q32 Q33 Q34`.
   - The trace scripts write about 20 MB per brain to `runs/brain-audit/out/`; these files are not in the repo.

Not verified: a full setup from a fresh clone on another machine has not been tried. Expect to fix a path or two.

## Most useful next steps (in order)
1. **Attack the framing, not just the parts.** Read `REVIEW.md` "Where we most want to be proved wrong". The strongest suspects are:
   - one number set per cell type;
   - the 1-2 s held-still test without movement feedback;
   - the hand-set shape of the wind input.
2. **Look for a missed recording.** We need a recording of any cell whose left-versus-right response to wind changes when smell is present, before the fly's first turn. Strong candidates are lateral horn outputs, PFL2/PFL3, DNa02, DNa11, DNa15, DNp15 and SAD005-008.
3. **Prepare, but do not apply, a labelled stand-in.** Option (b) needs the owner's yes.

## Where things are
| What | Where |
|---|---|
| All test plans and results, newest first | `docs/tracks/smell-wind-trace-PLAN.md`, `quiet-relays-PLAN.md`, `left-out-connections-PLAN.md`, `turn-starter-PLAN.md`, `confirm-cause-PLAN.md` |
| Literature notes and helper answers | `runs/brain-audit/lit/` |
| Last walking test, every trial (brain T = taught) | `runs/brain-audit/out/e_rows.csv` |
| How this snapshot is published (private notes left out) | `runs/brain-audit/publish.sh` |
