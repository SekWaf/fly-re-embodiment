p = "docs/tracks/quiet-relays-PLAN.md"; s = open(p, encoding="utf8").read()
def r(a, b):
    global s; assert s.count(a) == 1, a; s = s.replace(a, b)
r("does not turn the fly, so its silence is not a sufficient cause.", "on its own does not turn the fly in clean wind, so waking this cell alone is not a rescue. Not tested: SMP108 awake together with UpWiN or vinegar.")
r("so this probably does not go through the goal circuit.", "but no arm interrupted the goal circuit, so the route is unknown. All three intervals cross zero.")
r("+40 Hz therefore raises it 1-2 Hz by arithmetic whatever its resting level.", "with the fitted strengths +40 Hz adds a direct drive of only 1.78, 0.66, 0.95, 0.68 Hz (measured change 1.8, 0, 0.9, 0; threshold and feedback matter too). Dividing every cell's input by its total contact count is our modelling choice; Liu 2022 found contacts per cell SURFACE predict the response (R2 0.77). Worth testing.")
s += """
## Independent check (Astra, 2026-12-16 19:15; lit/quiet/check_answer.md)
Tables reproduce; no leak between arms; the changes and forced cells really arrive. Wording corrected above on three points. Notes: '333 ms' is 340 ms (17 steps of 20 ms); the 'both' arm changes two settings; the cord control changes 2,993 types against 6,782; this run did not save raw wind-side turns (the turn-starter rerun did check mirrored inputs).
Suggested next: one held-still replay, vinegar or clean air in mirrored wind, following smell x wind stage by stage against the published recordings (AD1b2, then hDeltaC/K, then the turn cells) to find the first place it is lost.
"""
open(p, "w", encoding="utf8", newline="").write(s)
p = "docs/tracks/turn-starter-PLAN.md"; s = open(p, encoding="utf8").read(); r("-0.01 (-0.01 to 0.00)", "0.00 (-0.02 to 0.01)"); r("0.35 (-0.42 to 1.12)", "0.35 (-0.41 to 1.12)"); open(p, "w", encoding="utf8", newline="").write(s)
p = "../../../.agent/STATUS.md"; s = open(p, encoding="utf8", newline="").read(); i = s.index("2026-12-16 16:35")
s = s[:i] + "2026-12-16 19:20 PT - Quiet relay cells: NOT supported as the cause (docs/tracks/quiet-relays-PLAN.md in astra63, independently checked). Waking unrecorded central cells gives no UpWiN or smell turn; recipe unchanged, v11 stays. No jobs running. WAITING on owner: go on with the stage-by-stage smell x wind trace against recordings (recommended)? Fresh fit still paused.\n\n" + s[i:]; open(p, "w", encoding="utf8", newline="").write(s)
p = "../../../.agent/tasks/session-c7f34232.md"; s = open(p, encoding="utf8", newline="").read(); i = s.index("| 63 |"); r("then repair them from published measurements | not done (running) |", "then repair them from published measurements | not done (check finished and confirmed by a second agent: not the cause, so nothing was repaired) |") if "| 63 |" in s else None; open(p, "w", encoding="utf8", newline="").write(s)
