# Real flies that stop just out of reach of sugar, vs our fly (2026-11-30)

Why: in the 16-seed food test (docs/tracks/find-food-confirm2-PLAN.md) the candidate twice stood
still for about 25 s with the left middle foot on sugar and the head centre 2.8-3.0 mm from the
patch centre (feeding reach 2.5 mm), and never ate. The foot-on-sugar stop (owner-approved
stand-in: walking drive x0.15 while any foot is on sugar) holds it there for as long as the foot
stays on the sugar.

Measured (scripts/real_stop_outside_reach.py, Corrales-Carvajal et al. 2016 tracks, 146 flies,
50 frames/s, no wind; output docs/tracks/real-stop-outside-reach.json): every stop of at least
1 s (body displacement over 0.2 s below 0.5 mm/s) that begins with the head centre 2.5-3.5 mm
from a sucrose patch centre (1.5 mm radius) and no feeding-close head in the second before.
- 3363 such stops. Stop length: median 2.8 s (quartiles 1.6-5.8 s); 12% longer than 10 s, 3%
  longer than 25 s.
- Afterwards 29% bring the head within feeding reach within 5 s, 56% within 30 s (median 4.8 s);
  to get there the body moves a median 0.66 mm. 36% walk beyond 5 mm first.
- With a looser stop threshold (1.0 mm/s): median 3.1 s, 5% longer than 25 s, 60% reach within
  30 s, 36% leave first. So the result does not hang on the threshold.
- Limits: legs are not tracked, so whether a foot was on the sugar is unknown (a fly with the
  head 2.5-3.5 mm from the centre can have a leg on the patch, but need not); flies had other
  patches nearby and no odor plume; whether the fly had just eaten is not separated.

Our fly: stops of this kind last the rest of the trial (25 s, 2 of 16 candidate trials; 0 of 16
with the measured smell input) and never end in the head reaching the sugar. Real stops just out
of reach are short (about 3 s) and end in a small step closer (about 0.7 mm) or in walking away.
What ends the real stop (which neurons, which signal) was not looked up: UNVERIFIED.
