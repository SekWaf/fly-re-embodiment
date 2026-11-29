# Plan: does the brain reproduce the real one-antenna odor see-saw in DNa02? (written 2026-11-29 02:10, before any run)

## Real fly (what we compare against)
Rayshubskiy et al. 2024, eLife RP102230, Fig 5A (full text read, docs/tracks/odor-steering-lit.md):
CsChrimson in the Orco smell receptor neurons, one antenna lit for 0.5 s (11 s apart), walking fly,
n = 4 flies. DNa02 fires more on the lit side; on the other side it hyperpolarizes and its spiking
is suppressed; the fly turns toward the lit side. Same in immobile flies (Fig 6C/D).
Rates in the figure are not read (by eye roughly tens of spikes/s, UNVERIFIED) and not used below.

## Model
Open loop, the loop brain of scripts/feed_closed_test.py (the brain used in the food tests: legacy
smell settings, walking stand-in drive on DNa01/DNa02, nothing else added). Stimulus: every
receptor neuron of the 32 glomeruli whose measured receptor is an Or receptor (Orco partners;
sensillum-named and Ir/Gr types left out), on one antenna only (FlyWire side of the receptor
neurons = the antenna they come from; their axons reach both antennal lobes as in the real fly),
Poisson 125 Hz (the loop's full-odor rate), 0.5 s. 1 s settle, then 3 x (left 0.5 s, 2 s gap,
right 0.5 s, 2 s gap). Seeds 1000-1003. scripts/fictive_odor_test.py.

## Measure
Per seed: ipsi change = mean over the 6 trials of (DNa02 rate on the stimulated side during the
0.5 s stimulus minus its rate in the 0.5 s before); contra change the same for the other DNa02.

## Criterion (judged once, on the 125 Hz Orco block)
MET if in at least 3 of 4 seeds ipsi change > +2 Hz AND contra change < -2 Hz.

## Also reported, not judged
Same at 40 Hz; the loop's own vinegar inputs only (6 glomeruli) at 125 Hz; DNa01.

## What each outcome means
- MET: the brain has the real see-saw for lateral odor; the both-sides DNa02 drop seen in the wind
  tunnel is about odor on both antennae (not tested in real flies).
- NOT MET: a concrete mismatch with a real recording; next, trace which inputs cause it
  (scripts/odor_dn_trace.py report) and look for the missing real mechanism. No tuning to pass.

## Result (judged once, 2026-11-29 03:08)
MET: 4 of 4 seeds show the real see-saw for the 125 Hz Orco block. Mean over seeds: DNa02 on the
stimulated side +13.9 Hz (seeds +10.7 to +17.7), on the other side -28.3 Hz (-26.0 to -30.7).
The fly would turn toward the stimulated antenna, as in Rayshubskiy Fig 5A.
Not judged: at 40 Hz the other side still drops (-11.3 Hz) but the stimulated side does not rise
(+0.3 Hz; 1 of 4 seeds see-saw). With only the loop's 6 vinegar glomeruli at 125 Hz, the other
side drops strongly (-44 Hz) and the stimulated side barely rises (+1.2 Hz; 2 of 4). DNa01:
stimulated side +7.2 Hz, other side +1.1 Hz.
Meaning: the brain's wiring carries the real lateral see-saw when many receptor types fire; the
inhibition of the far side is the stronger, more robust half. The loop's narrow 6-glomerulus
input mostly gives the inhibition half. Real vinegar activates more receptor types (DoOR), which
the measured-smell option (step 4) supplies; the food tests still use the 6-glomerulus input.
