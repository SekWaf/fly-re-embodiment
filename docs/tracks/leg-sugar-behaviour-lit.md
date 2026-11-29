# What a real hungry fly does after a leg touches sugar: literature notes

Date: 2026-11-29. Literature only; no code changes, no simulation run.
Reading status is marked on every claim: "read" = I opened the full text (via PMC, Europe PMC, bioRxiv or the journal page) and the page gave the passage; "abstract only" = I saw only an abstract or a search-engine summary; "UNVERIFIED" = not looked up, or only recalled from memory. Several PMC pages were blocked by a bot check, so some papers were read through Europe PMC instead, and some could not be read at all (listed at the end).

## Short answer for the simulation

1. The published record does NOT describe the fly turning toward the touched leg's side, stepping back, or any other reorientation. What it does describe is: stop walking, lower the body, and extend the proboscis (PER). The main source is a review (Thoma, Kobayashi, Tanimoto 2017, eNeuro 4(6), PMC5694965, read): as soon as a hungry fly steps on food it suppresses movement (their Fig. 1B), lowers its posture (Fig. 1C), then extends its proboscis (Fig. 1D).
2. So the real mechanism that brings the mouth to the food is most likely the proboscis itself, which is extended and can reach to the food (see section 1c), not whole-body steering. This is an inference from the sequence above, not a measured statement about 1-2 mm gaps. UNVERIFIED for the exact distance a real proboscis can bridge (I did not look up proboscis length or reach).
3. Our current stand-in stops the legs but has no proboscis-extension step triggered by tarsal sugar. The real brain pathway for that step exists in the connectome (section 4). Tarsal sugar contact drives proboscis extension and walking suppression at the same time, through the same leg sugar neuron type.

## 1. What happens after one tarsus touches sugar

### 1a. Stop, lower, extend (read, review)
- Thoma, Kobayashi, Tanimoto 2017, eNeuro 4(6), "The Role of the Gustatory System in the Coordination of Feeding", Fig. 1B-D (read via Europe PMC): stop, lower posture, extend proboscis (lifting the rostrum, extending the haustellum, spreading the labella).
- The same review says later steps of the extension sequence can be triggered without the earlier ones, which suggests separate central commands rather than one fixed chain (read).
- The review gives NO latency numbers, and no per-leg probabilities (read; it states this absence in effect, I found no numbers).

### 1b. Which legs elicit PER, latency, probability
- I found NO paper that compares foreleg, middle leg and hind leg PER probability or latency in Drosophila. Searches returned nothing; this is a gap, not a negative result. UNVERIFIED beyond that.
- Thoma et al. 2016 (Nat Commun 7:10678, PMC4762887, read) measured PER to tarsal sucrose with the ascending-neuron-silenced flies, but the text does not say which legs were stimulated and the per-concentration probabilities are only in Fig. 5c,d and Supplementary Fig. 6. Reported: silencing the brain-projecting tarsal sweet neurons significantly impaired tarsal PER at 1 mM and 10 mM sucrose (Fig. 5c).
- The anatomy: Drosophila foreleg has about 28 taste sensilla, middle leg 21, hind leg 22 (Ling et al. 2014, PMC4028494, read; their discussion says 26 for the foreleg). They recorded from foreleg sensilla only (12 sensillum pairs, 40 compounds); the hind leg could not be recorded and the middle leg only partly. No behaviour numbers (read).
- Convention in the field is that the foreleg is the stimulation site for PER (search summary only, abstract only). Whether middle and hind legs are as effective behaviourally is UNVERIFIED. The connectome (section 4) shows middle and hind leg bristles do contain sugar-type ascending cells (LgAG1 and LgAG2 appear in all six legs), so a mid-leg touch has an anatomical route to the brain.
- The PNAS 2021 paper that I only saw in a snippet says odour and mechanosensory input modulate the PER (abstract only).

### 1c. Does the proboscis reach the food
- McKellar et al. 2020 eLife, "Controlling motor neurons of every muscle for fly proboscis reaching" (abstract only, search snippet): the proboscis can reach toward a placed target using taste information from the legs. I did not read the paper, so no distance numbers. UNVERIFIED: how far a real proboscis reaches; anything the simulation relies on must be looked up.
- Proboscis held extended for about 2 to 3 s per bout in a posture-tracking study (arXiv 2309.04044, abstract only). That is spontaneous extension, not tarsal-triggered.

### 1d. Stop duration, movement while stopped
- Thoma 2016 Fig. 6 (read): wild-type flies on 2 M sucrose showed significantly reduced linear AND angular velocity versus water (Mann-Whitney p<0.001; n=12 on water, 11 on sugar, Fig. 6i,j). Flies on sugar "showed little movement". Speed in mm/s is only in Figs 6g,h and the supplement, so I have no numbers. The experiment is a whole arena covered with sugar, not a small patch, so it does not give a stop duration for a single leg contact.
- The review does not give stop durations (read).
- No paper I found gives how long a fly stays stopped after a single leg touch on a small patch. UNVERIFIED. Possible source not opened: Hughson et al. 2021 Front Behav Neurosci 15:640146, adult foraging assay (PMC8026880, blocked by bot check, so not read).

## 2. Local orientation toward the stimulated leg
- I found no Drosophila paper describing a turn toward the stimulated leg. Searches for Dethier's "The Hungry Fly" (1976) and blowfly work gave no passage on this. Dethier's tarsal papers I only saw as search snippets (abstract only): sugar on tarsi causes proboscis extension and drinking (1952), and a contralateral interaction where a bitter-ish stimulus on one leg can block PER to sugar on the other leg (1953). Neither describes turning toward the touched leg.
- Conclusion: "turn toward the stimulated leg" has no support I could find. Do not build it. It remains UNVERIFIED whether older blowfly papers describe it; I did not open Dethier's book or the 1950s papers.

## 3. Local search (Dethier's "dance")

### 3a. Is it triggered by tarsal contact alone?
- Murata, Brockmann, Tanimura 2017, J Exp Biol 220:3231-3237 (read): it was triggered by drinking a sweet solution (0.1 microlitre drop, flies starved about 24 h, 3 min recordings at 30 frames/s, Fig. 1). Flies lacking external taste bristles still searched (poxn flies, Fig. 4, n=10), and pharyngeal sugar neurons were necessary and sufficient. The authors state that tarsal stimulation alone did not start a search ("results not shown", no sample size). Weak evidence: it is an unshown statement. Not tested with numbers.
- Corfas, Sharma, Dickinson 2019, Curr Biol 29(10):1660-1668 (read via PMC6532790): optogenetic activation of peripheral sweet neurons (Gr5a-GAL4, labels only peripheral, not pharyngeal, sugar neurons) produced local searches almost identical to Gr43a-GAL4 (Fig. 1, Fig. S2). So pharyngeal ingestion is NOT strictly required. The text says "peripheral", not "tarsal", so which organ is not settled. Other food-related cell groups also triggered search; the search area was about 30 cm^2; 1 s light pulse then 9 s refractory (Methods); excursion rings 5.67 and 7.09 mm. Activation of sweet neurons also reduced or stopped locomotion (Fig. S4B-C). Turn rate, angular speed and forward speed values are not reported in the text.
- The two papers disagree on this point. A real tarsal touch alone leading to search is therefore unresolved; ingestion clearly produces it.

### 3b. Numbers after real sucrose ingestion
- Brockmann et al. 2018, Front Behav Neurosci 12:280 (read via Europe PMC): after a 0.1 microlitre drop of 200 mM sucrose to flies starved 24 h, flies walked in fairly straight bouts with frequent short stops and sharp turns during the stops (Fig. 1). The text gives no turn rate or speed numbers (they are in figures only). Return criteria: inner circle r0 = 2.5 mm, outer r1 = 4 mm. Median radial distance fell from 13 +/- 8 mm to 5.5 +/- 4 mm with a black dot under the drop (Fig. 7A). Flies carried out path integration; displacing them about 40 s after feeding they still headed back toward the start (Fig. 6, n=9). Light helped return accuracy (p = 0.018).
- Murata 2017 (read): activity rate was defined as the share of walking above 2 mm/s; mean speed was not affected by sugar concentration (Fig. 1, no text numbers); search recorded up to 3 min.
- Kim and Dickinson 2017 (Curr Biol, idiothetic path integration with yeast): only seen as a citation in other papers, not opened. UNVERIFIED. Dethier 1957 and the blowfly description (tight turns, front tarsi flexed, repeated proboscis extension) came from a search summary of a ResearchGate paper (abstract only).

## 4. Neurons that carry leg sugar information to the brain

All of the below were read unless stated.

- Thoma et al. 2016 (Fig. 3, Fig. 4b-d, read): 2 to 4 "ascending tarsal GRNs" (atGRNs) project through the cervical connective to the gnathal ganglia (the SEZ region); 9 to 10 "segmental tarsal GRNs" (stGRNs) end in the thoracic ganglia. The genetic subtraction Gr64f-minus-Gr5a labels only 1 to 2 pairs of atGRNs in the forelegs, innervating a distal pair of taste hairs under the claws. Brain-projecting atGRNs matter for feeding initiation (silencing reduced appetitive memory, Fig. 5e). Surprising detail: Thoma's Fig. 7l says silencing the atGRNs did NOT abolish sugar-induced suppression of walking or turning; Gr5a-GAL4 silencing did (Fig. 7d). The locomotion stop is therefore carried at least largely by the thoracic (segmental) neurons, which is the pathway our brain-only fly does not have.
- Tastekin, ... Jefferis, Ribeiro 2025, bioRxiv 10.1101/2025.08.25.671814 (v2), "From Sensory Detection to Motor Action: The Comprehensive Drosophila Taste-Feeding Connectome" (read, bioRxiv full text, partial; a ScienceDirect Cell 2026 version exists, abstract only, 403 on fetch):
  - Leg bristle ascending GRNs (lgAGRNs, Fig. 5) project directly to the SEZ through the cervical connective. Nine types, LgAG1-9. In FlyWire (FAFB) they correspond to types SA_VTV_1-5 and SA_VTV_7-10. LgAG1 and LgAG2 come from all six legs; LgAG3, LgAG4, LgAG8 only from middle and hind legs; LgAG5, 6, 7, 9 mainly from forelegs. LgAG2 matches Gr61a-GAL4 and is proposed to signal appetitive tastants; LgAG1 matches Gr33a-GAL4 (aversion). This is the best direct answer to "which cells carry tarsal sugar to the brain, in FlyWire".
  - Leg bristle local GRNs (lgLGRNs, Fig. 6) end in the VNC leg neuropils. LgLG4 matches Gr64f-GAL4 and Ir56b-GAL4 and is proposed to mediate sugar and low-salt attraction; LgLG3 is proposed to express Gr5a.
  - Downstream circuit for LgLG4 (Fig. 9): reaches Bract II via the ascending neuron AN01B004, then to proboscis motor neuron MN9 through the premotor cells Sink, Synch and Roundup. The same input reaches Foxglove, a GABAergic cell that suppresses forward walking, directly via AN01B004 and indirectly via Sink and Synch. Another ascending neuron, AN05B106, links LgLG4 to the pharyngeal-pump motor neuron MN11D and crop-entry motor neuron CEM (Fig. S14B,C). DNg103 (predicted GABAergic descending cell) gets direct LgLG4 input and feeds back inhibition; via AN01B004 and GNG250 it connects to Bluebell, which induces stopping (Fig. 9F). Foxglove inhibits the forward-walking descending cells BDN2 and oDN1 (Fig. 9D, via labellar input).
  - Caveat: this preprint is a MALE CNS volume (with MANC/FlyWire matching), and these ascending neurons are cells whose cell bodies lie in the nerve cord. A brain-only FlyWire fly has the axon terminals of the ascending neurons but not the nerve-cord part of the path. The FlyWire names are given for the lgAGRN types (SA_VTV...); the AN names are male-CNS style names, and FlyWire/BANC cross-matching was not checked. UNVERIFIED which FlyWire ID corresponds to AN01B004. No behaviour numbers in this preprint (read).
- Walker, Pena-Garcia, Devineni 2025, Sci Rep 15, "Connectomic analysis of taste circuits in Drosophila" (read via Europe PMC): traced only labellar taste neurons in FlyWire; leg taste neurons were NOT traced. Ascending neurons are 8 to 13 % of second-order neurons per modality (Fig. 2e) and are speculated to carry leg taste input. Table 1 lists classes: ascending sugar 9, water 4, bitter 5, IR94e 3 (second order); 17, 6, 18, 13 (third order). No specific ascending types named. Useful as a count only.
- Thoma 2017 eNeuro review (read): two sets of second-order taste neurons in the thoracic ganglia get leg sugar input; activating them is sufficient but not necessary for PER (Fig. 2C). Brain-projecting leg GRNs go directly to the brain.
- A search snippet (abstract only, source not opened) said that leg chemical stimulation did not activate a PER-input neuron class in one study; that cuts against a simple leg-sugar-to-PER link. Not verified; do not rely on it.
- Sapkal et al. 2024 Nature: I could not find a paper by that name through two searches. UNVERIFIED that it exists as described; I did not read it. Same for Kohatsu 2022, Shiu, Bohra and Yapici in connection with leg sugar neurons: not looked up.

## 5. Walking speed and stopping on sugar versus off it
- Thoma 2016 Figs 6 and 7 (read): wild-type on 2 M sucrose versus water, both linear and angular velocity significantly lower on sugar (p<0.001, n=12 and 11). On water, initial velocities were high (startle after introduction) and settled after 20 to 30 s. Flies chose the sugar half within the first 20 to 30 s in the choice assay (Supp. Fig. 1). Numbers in mm/s are only in the figures; I could not extract them. Flies with silenced segmental neurons stayed restless on sugar. Centroid tracking error 0.108 mm (Methods).
- No stop-duration value for a single small patch was found anywhere (see 1d).

## What this means for the simulation (suggestions only, for the owner and design doc to decide)
- Evidence supports: leg sugar contact -> stop walking AND proboscis extension, with proboscis extension carried by the ascending leg sugar neurons into the brain (SEZ), and the stop carried at least partly by segmental neurons in the nerve cord.
- Evidence does NOT support: turning toward the touched leg, stepping backward, or a measured stop duration.
- Open question that decides whether our stuck fly is unrealistic: whether a real fly with a middle leg or foreleg edge on the sugar, mouth 1 to 2 mm away, extends the proboscis far enough to reach. Needs the proboscis reach in mm (McKellar 2020, not read) and then one more test: is there a leg sugar to PER path in the FlyWire brain (the lgAG types, SA_VTV_*) so the brain can trigger PER by itself.

## Not read or not found (be aware)
- Dethier 1976 "The Hungry Fly" and the 1950s blowfly papers: not opened (only snippets).
- Kim and Dickinson 2017; McKellar 2020; Hughson 2021; PNAS 2021 on PER modulation; Sapkal 2024: not opened or not found.
- Per-leg PER probability and latency numbers: not found in any source.
- Turn rate, forward speed in mm/s and stop duration after sugar: figures only, not extractable from text.
