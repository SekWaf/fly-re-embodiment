# Advisor brief 3 (Fable 5.2 high, via the owner's API) - 2026-12-08 02:25 PT
You are the ADVISOR; read-only (no edits, no simulations). Project folder = current directory.
Read: AGENTS.md ("Unbiased tests"), .agent/DECISIONS.md (D-FLY-5 card and Locked section), your previous answer
runs/orchestra/fable-answer-2.md, docs/tracks/walkmode-wind-PLAN.md (Result + Addendum), docs/tracks/walkmode-gain-PLAN.md
(Result), docs/tracks/lateral-signal-trace.md (last two sections, wiring of the wind -> MDN brake route),
runs/walkmode-gain/score.json. Owner is away until afternoon; D-FLY-5 (walking mode) and any antenna evening-out are
owner decisions and stay OFF in the model default; we may run exploratory held-still tests with owner-approved values
(wind gain 5/15/40) and diagnostic arms, each with a reviewed PLAN.

Since your last answer: your analysis C was done (wind -> GNG316 -> DNpe023 -> MDN -> inhibitors -> both DNa02).
Your gain prediction: brake grows at every step (8/8); H at 40 floor-limited. Count-matched arm: one-sided brake mostly
gone, H 7 -> 14.2 deg/s (descriptive). The female map's wind->MDN route is relatively 2-5x weaker. The one dual DNa02
recording (<100 MB) gives decoder slope 3.4-5.2 deg/s/Hz, supporting 4.

Questions (answer each in <= 8 bullets, cite files/lines; mark anything from memory UNVERIFIED):
1. What now most limits H (14 vs bar 20; real ~50-100 deg/s)? Candidates: residual brake, the left lean (+9.8 wind
   off), walking-mode drive noise, decoder, wind gain choice (5 might be better: brake small), smell gating absent.
2. The single most informative next held-still test for tonight (~2 brain-hours, 2 workers), with arms, seeds (use
   145-152 or later), measure, and a prediction that can fail. Keep one factor per comparison.
3. Is the MDN brake plausibly real-fly physiology at our wind level, or a model artefact (e.g. JO-E rates too high for
   steady 150 mm/s airflow, all E subtypes driven equally)? What measured numbers would size it (Mamiya/Dickinson JO
   wind responses, Suver 2019, Okubo 2020)? Say what you could not check.
4. Anything we are doing wrong.
Write the answer for the orchestrator (Claude); plain, concrete. Under 900 words.
