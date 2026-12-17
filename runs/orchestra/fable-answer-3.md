# Advisor answer 3 (2026-12-08)

**Main reading:** in the matched arms H = 14 is one wind direction steering at about 31 deg/s and the other at about 0. This is my descriptive reading of `runs/walkmode-gain/score.json`, an observation and not a test.

## 1. What limits H
- **Only wind from the right steers.** Matched arms, shift from wind off: right wind −31.2 (SD 12.7, 0/8 positive), left wind −2.8 (SD 14.9) (`score.json:176-181, 200-205`). A mirrored left response would put H near 30.
- **Same pattern at gain 5 with no brake.** Right −15.8 (SD 6.3, 0/8), left −2.1 (`score.json:188-193, 212-217`), so gain 5 only gives a smaller signal (H 6.8).
- **Residual brake is not the limiter** in matched arms (0.14 and 0.20, `score.json:107-136`).
- **The steering is still inhibition.** Matched right wind takes left DNa02 from 17.7 to 10.3 Hz and leaves the right cell alone (15.3 to 16.1). The excitatory two-step wiring favours the same-side DNa02 (`runs/walkmode/jo_to_route.csv:44-45, 60-61`), which would predict downwind.
- **Suspect: the right antenna's E path.** E_right reaches DNpe023 7x more weakly per cell (`lateral-signal-trace.md:50`), and right JO-E has 126,799 outgoing contacts against 276,123 on the left (`brain-food-benchmark.md:2759-2764`).
- **Front wind agrees.** It shifts yaw −11 to −14 at gains 5 and 15, though E_left's larger total is not excluded as the reason.
- **Not noise or decoder.** H has SE 2.5, so 14.2 sits 2.3 SE under the bar. The top measured slope (5.2) gives about 18.
- **Lean and smell gating.** The lean cancels in H; smell gating is untested.

## 2. Tonight's test: single wind-cell groups, held still
- **Question:** which group carries the turn, and does the right antenna mirror the left at equal total drive?
- **Fixed:** walking mode on (177 Hz × 2 mV), smell 0.044, gain 15, 4 s, seeds 145–156 (n = 12), 8 arms, 96 trials.
- **Arms:**
  - wind off
  - E_left only × 110/157, and E_right only (mirror pair, 1167 Hz each)
  - C_left only × 22/46, and C_right only (mirror pair, 233 Hz each)
  - matched left and matched right composites (registered replication of H = 14.2)
  - matched front (both E, equal totals)
- **Measure:** per-seed shift from wind off in yaw and in DNa02 left and right separately; brake; DNpe023 and MDN per side.
- **Input check:** only the named group rises above wind off, and no arm puts DNa02 under 5 Hz.
- **Predictions**, each beyond SD and in at least 9 of 12 seeds:
  - P1: E_left alone shifts yaw rightward, by at least half the matched right-wind shift.
  - P2: E_right alone gives no leftward shift (within SD). A leftward shift counts against me and means C_left or an interaction cancels it in left wind.
  - P3: both C-only arms are within SD.
  - P4: matched front shifts rightward. Within SD means the earlier front shift came from cell totals.
  - P5: H replicates above its SD but below 20.
- **Cannot show:** which downstream step is missing on the right, or anything in a walking fly.

## 3. Is the MDN brake real?
- **The route is plausible.** Hampel et al. 2020 (abstract, from a search snippet) says JO subgroup activation gives antennal grooming plus wing flapping or backward walking.
- **Which subgroup backs up is not confirmed.** The reviewer summary pairs C/E with wing flapping and F with avoidance; my memory agrees (UNVERIFIED). If so, C/E driving MDN this hard is suspect. Check whether GNG316, DNge027 and DNg22 are mainly JO-F targets and whether our E list contains F-like cells.
- **The strength looks like an artefact (my inference).** MDN at 40–60 Hz per cell (`score.json:293-305`) is a backward-walking command, but real flies walk upwind in wind of this order (Álvarez-Salvado 2018, UNVERIFIED).
- **A brake at higher speed is real.** Yorozu 2009 reports wind stopping walking, with C/E cells required and tonic. The only speed I saw is 0.9 m/s for imaging (snippet), six times ours.
- **Numbers that would size it:**
  - Yorozu's lowest air speed that stops walking.
  - Suver 2019 wind speed, antennal deflection, and APN2/APN3/WPN responses, so the JO gain can be set to make the model's second-order cells match.
  - Okubo 2020 ring-neuron wind responses.
  - Mamiya & Dickinson JO response against deflection size (UNVERIFIED that it has this).
- **Model-side causes to consider:** every E cell driven equally, no adaptation, 4 s from rest.
- **Could not check:** PMC, bioRxiv and eLife blocked automated fetch, and the saved Yorozu PDF was unreadable here. Every literature number above is a search snippet or memory.

## 4. What I think is wrong
- **"Cell count explains the asymmetry" is too specific.** Matching cut total E_left drive by 30%, and the right-wind brake jumps from 0.00 to 0.75 between gains 5 and 15. A threshold in total drive fits equally, so a gain near 10 might do the same without evening out the antennae.
- **The D-FLY-5 card overstates** (`DECISIONS.md:13`). "Confirmed … doubles, every run" rests on an unregistered, nominally paired comparison. Label it descriptive until P5 replicates.
- **H hides one-sidedness.** Lead with per-arm shifts. "Toward the wind" holds for right wind only.
- **The card's two entries disagree on which arm carries it** (`DECISIONS.md:11` against `walkmode-gain-PLAN.md:96`). The wind-off baseline moved from −6.2 without smell to +9.8 with smell, across seed sets.
- **Standard gain 15 is also floor-limited.** Right wind leaves DNa02 at 3.5/4.8 Hz (`score.json:65-68`), but the clause covered only gain 40.
- **Report yaw per second** from the saved traces, to separate the onset from the steady state.
- **The 20 deg/s bar is a noise-based bar**, not a real-fly rate.

Sources: [Hampel 2020 eLife](https://elifesciences.org/articles/59976v1), [its peer review](https://elifesciences.org/articles/59976/peer-reviews), [Yorozu 2009 (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC2755041), [Suver 2019 (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC6533146)