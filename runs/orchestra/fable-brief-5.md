# Advisor brief 5 (Fable 5.2 high, via the owner's API) - 2026-12-08 07:40 PT
ADVISOR, read-only (no edits, no simulations). Project folder = current directory. Owner away until afternoon; D-FLY-5
(walking mode) and D-FLY-6 (mirror antenna) unanswered: both stay OFF by default; exploratory held-still tests with a
reviewed PLAN are allowed.
Read: AGENTS.md ("Unbiased tests"), .agent/DECISIONS.md (D-FLY-6, D-FLY-5), runs/orchestra/fable-answer-4.md (your last
answer), docs/tracks/walkmode-silence-PLAN.md (Result), docs/tracks/walkmode-mirror-PLAN.md (Observation),
docs/tracks/mirror-loop-trace.md (new tonight, observation from saved spikes + wiring), scripts/mirror_backtrace.py,
src/fly_reembodiment/encoders (wind encoder: left wind = C_left + E_right, right wind = C_right + E_left).

Since answer 4:
- Silencing test (readable, reviewed): left-antenna E wind turns the held-still brain right (-24.6 deg/s); with the two
  left PS059 cells silenced the turn flips to +83 (12/12). Left DNa02 with wind: 18.7 -> 10.0 Hz intact, 24.5 -> 37.2 Hz
  with PS059 silenced. AMMC003 521009, DNb06_L, DNp21_L, DNg29_L, MDN+DNpe023: no detectable change.
- Backtrace from saved spikes (mirror-loop-trace.md): left PS059's extra drive comes mainly from PS196_a on the other
  side, which is driven by a recurrent posterior-slope loop (PS047_a/b, PS196_a/b, PS099_b, PS234, PS261, WEDPN16_d,
  LAL156_a). Wiring of every loop link is roughly mirror-symmetric (within ~10-30%); under E_left the loop switches on
  in 12/12 seeds, under the mirrored right copies in 0/12. First relay cells (AMMC012 etc.) fire alike on both sides.
  Entry: AMMC012 (first relay, fires alike both sides) crosses the midline onto PS234/PS261; weights left->right 109/123 vs right->left 62/98 (crossing drive 70%). Hypothesis: threshold loop.

Questions (each <= 8 bullets; cite file:line; mark memory UNVERIFIED):
1. Is "a recurrent loop that the left input ignites and the mirrored right input does not, because of a modest
   entry-weight difference" the most likely reading? What else fits (e.g. bistability, one-sided baseline state of the
   loop at wind off, the mirror rule's kept same-side partners)? Cheapest check that tells them apart?
2. Direction: E_left belongs to wind from the RIGHT in our encoder, and the brain turns right, i.e. toward the wind.
   In a real fly smelling food, should wind from one side turn it upwind (toward the wind)? (Cite what you can; mark
   UNVERIFIED.) So is the left-antenna path behaving correctly, and only the right one missing?
3. Is that loop known in real flies (PS047/PS196/PS099/PS059: neck or steering cells? wind? visual?) — UNVERIFIED if
   from memory.
4. Given "find the root cause, don't patch" (owner, Locked 2026-12-07), what is the single most useful thing in the
   next ~4 hours, and what should go to the owner as decisions when they return (plain words)?
5. Anything we are doing wrong.
Under 900 words, plain and concrete.
