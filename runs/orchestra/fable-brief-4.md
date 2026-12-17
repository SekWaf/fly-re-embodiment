# Advisor brief 4 (Fable 5.2 high, via the owner's API) - 2026-12-08 05:10 PT
ADVISOR, read-only (no edits, no simulations). Project folder = current directory. Owner away until afternoon; D-FLY-5
(walking mode) and D-FLY-6 (mirror antenna) unanswered: both stay OFF by default; exploratory held-still tests with a
reviewed PLAN are allowed (owner-approved wind gains 5/15/40).
Read: AGENTS.md ("Unbiased tests"), .agent/DECISIONS.md (D-FLY-6, D-FLY-5), runs/orchestra/fable-answer-3.md (your last
answer), docs/tracks/walkmode-groups-PLAN.md (Result), docs/tracks/walkmode-mirror-PLAN.md (Result + Observation),
runs/walkmode-mirror/mirror_break.csv, src/fly_reembodiment/brain/malecns.py (mirror_antenna_wind_cells, _counterparts),
.agent/handoffs/overnight-wind-steering-2026-12-08.md.
Your P1-P5 held. Then the mirrored right antenna (even-split mirror rule) did not steer (run not readable: wind-off right
DNa02 14.5 Hz < 15); the left response runs through one AMMC003 cell (521009, +84 spikes), whose mirrored input is spread
over 3 right cells that stay at 0.
Questions (each <= 8 bullets; cite file:line; mark memory UNVERIFIED):
1. Is the dilution hypothesis the most likely reason? What cheap check from saved data or wiring alone (no run) would
   confirm or reject it (e.g. compare summed weight from E_left onto AMMC003 521009 vs from copies onto each right cell;
   right AMMC003 cells' other inputs)?
2. Is there a principled, reviewable mirror rule that avoids dilution (e.g. pair each left target with ONE right cell by
   best input/output similarity) without inventing wiring? Risks?
3. Given the owner's goal (fly finds food by smell + wind, brain alone, measured numbers only), what is the single most
   useful thing to do in the next ~6 hours before the owner returns, and what should be put to the owner as decisions?
   Consider also: female map (complete antennae but strong left lean, docs/tracks/flywire-sides-PLAN.md).
4. Anything we are doing wrong.
Under 900 words, plain and concrete.
