# Mechanisms research: hunger -> odor seeking; local search after eating
Read in PMC full text unless marked. No files downloaded. "FIG-ONLY" = number lives only in a figure I could not read numerically. UNVERIFIED = not read in source.

## 1. HUNGER changes food-odor seeking

### Root et al. 2011 Cell (PMC3073827; full text read, via summarising fetch)
- Starvation: 17-24 h water only (Fig 1, Methods). 4-6 h gave "similar results" (Methods).
- Time course (Fig 2C-E): DM1 PN response and food finding rise up to ~4 h; NOT further increased at 12 h. (Plateau by ~4 h.)
- PN calcium imaging (GCaMP, dendrites) to cider vinegar 0.1% SV: starved ENHANCES DM1, DM2, DM4; DECREASES VM2 and VA3 (Fig 1A-C). Amplitude changes, kinetics unchanged. % change: FIG-ONLY (no spikes/s anywhere; no ephys).
- Single odorants (Fig 1D-E): ethyl acetate 1% SV -> DM1, DM4 enhanced; ethyl hexanoate 0.1% SV -> DM2 enhanced, VM2 not; 2-phenylethanol 0.5% SV (VA3) and 3-heptanol 0.1% SV (VM2) not modulated.
- ORN terminals (Fig 4B-C, vinegar 0.1% SV): DM1/DM4/DM2 up; VM2 suppressed at low conc.; VA3 unchanged. So the change is at the ORN axon terminal (presynaptic), not PN-intrinsic. sNPFR1-RNAi in PNs: no effect (Fig 3D).
- Mechanism numbers: sNPFR1 mRNA in antennae ~4x up with starvation, sNPF mRNA unchanged (qPCR, Fig 7B). Insulin signalling (InR-CA in ORNs) blocks it; wortmannin 25 nM/LY294002 30 uM in fed flies mimic starvation (Fig 7).
- sNPF 10 uM on DM1 ORN terminals: enlarges evoked Ca transient in starved flies only (Fig 4D-F; nerve stim 16 pulses, 100 Hz). DM1/DM2/DM4 yes; VM2/VA3 no. Per-glomerulus knockdown: Or42b->DM1, Or22a->DM2, Or59b->DM4 each abolishes only its own glomerulus (Fig 5A).
- Behaviour (single female, 60 mm chamber, 10 min, source 5 ul 1:100 vinegar in agarose, "found" = >5 s within 5 mm): sNPF/sNPFR1 RNAi in ORNs -> longer latency (Fig 3); RNAi in DM1 ORNs alone significantly lowers finding, DM2/DM4 no effect (Fig 5B). Overexpressing sNPFR1 in Or42b in FED flies shortens latency and raises DM1 dF/F (Fig 6A-B); NachBac in Or42b gives starved-like finding. Effect-size numbers (fraction finding, seconds): FIG-ONLY. Text only says max ~60% found at 25% vinegar ("data not shown").
- Takeaway for sim: starvation = ORN->PN gain up for DM1, DM2, DM4 (Or42b, Or22a, Or59b ORNs), down for VM2, VA3; saturates by ~4 h. Magnitude not available from text; need to read Fig 1C/4C bars (UNVERIFIED numbers).

### Ko et al. 2015 eLife (PMC4531282; read)
- Starvation 16-24 h water (Methods). Behaviour = same trap-less chamber assay, 10 min. Appetitive index (Fig 1B, TEXT): starved flies 23 at 0.5% vinegar rising to 60 at 25%, then falling at higher conc.; starved > fed at all 0.5-100%. n=63-129.
- Parallel pathway: tachykinin (DTK, from local interneurons) suppresses Or85a ORNs -> DM5 (aversive at high vinegar). DM5 activates at 20% SV in fed flies but only at 80% SV in starved (Fig 2C, TEXT). DM1 responses saturate at those concentrations (so DM1 sensitization shows at LOW conc.: 0.2% SV imaging).
- sNPFR knockdown removes starved-vs-fed difference at 0.5-1% vinegar; DTKR knockdown acts at 5-25% (Fig 1C-D, TEXT). Both knocked down = starved looks like fed (Fig 1E).
- Peptides 10 uM; exogenous sNPF raises DM1 only, DTK lowers DM5 only (Fig 4; % FIG-ONLY).
- RNA-seq antennae (Table 1): sNPF-R count ratio 1.41 (starved/fed), Takr99D 1.67; 34 GPCRs up, 11 down.
- Takeaway: low concentration -> DM1 gain up (attraction); high concentration -> DM5 aversion pushed to higher threshold (shift ~4x, 20% -> 80% SV).

### Tsao et al. 2018 eLife (PMC5910021; first ~100k of 255k chars read) - downstream of ORNs
- Yeast-odor seeking rises roughly linearly with starvation duration up to 24 h (Fig 1A, shape only). Needs orco/Ir8a.
- Mushroom body: Kenyon cells needed; 5 MBON types needed (gamma1pedc>ab, gamma2a'1, a'2, b2b'2a, a3). Starvation raises odor responses in MBON-gamma1pedc>ab and MBON-a3, lowers gamma2a'1, b2b'2a, a'2 (Fig 5). KC responses unchanged -> modulation at KC->MBON synapses via dopamine neurons (PPL1-a3, PAM-b2b'2a etc. promote; PPL1-gamma1pedc opposes). No spikes/s.
- Relevance: the FlyWire connectome contains these MB cell types, but a LIF model without plasticity/neuromodulator state cannot capture "dopamine changes KC->MBON weights" unless we scale those weights; the scaling factors are not given as numbers.

### Not found / UNVERIFIED
- Sayin 2019 Neuron (octopaminergic MB neurons gate food-seeking persistence), Lin 2019: only secondhand mentions; nothing read. Sayin/Lin numbers UNVERIFIED.
- No paper I read gives PN spikes/s vs starvation (all calcium imaging). ORN->PN synaptic gain as a number: not reported (only dF/F %, FIG-ONLY).

## 2. LOCAL SEARCH AFTER EATING

### Correction on citations
- Brockmann et al. 2018 is "Sugar intake elicits intelligent searching behavior in flies and honey bees", Front Behav Neurosci (PMC6279864), not Curr Biol.
- Corfas et al. 2019 is Curr Biol 29:1660 (not eLife).
- "Titova 2023": I could not find it. UNVERIFIED/likely mis-remembered. Newest local-search work found: Goldschmidt et al. (Wurzburg), "Recent experience and internal state shape local search strategies in flies", Curr Biol 2026 (Janelia page abstract read; full text 403; PMID 41856102).

### Measured behaviour
Brockmann 2018 (read, PMC6279864): 24 h starved flies; 0.1 ul drop of 200 mM sucrose, eaten, tube removed; 3 min recordings. Return = leave r1=4 mm then re-enter r0=2.5 mm of drop site. Median time-averaged distance from drop: 13 +/- 8 mm in light vs 5.5 +/- 4 mm with black dot under drop (p=0.013); closer in dark than light (p=0.018, no medians). Water-fed flies stay less (stay time FIG-ONLY). Returns shown as dots; no mean returns/fly given. Moved flies ~40 s after feeding (passive displacement, n=9): flies' return direction consistent with path integration (p<0.0001 stat). Path integration holds in light and dark (bootstrap p<0.0001). The paper cites Dethier 1957.
Corfas 2019 (read, PMC6532790, first 100k chars; sugar drop size not in text I got):
- Fictive food: 1 s 628 nm light pulse each time fly enters 5.67 mm activation zone, 9 s refractory; arena 118 mm; 30 min activation (60 min in maze), after 10 min baseline; fly in darkness.
- Starved 33-42 h standard; 9-18 h shorter starvation gives fewer revisits (more starvation -> longer trajectories, more revisits; Fig 2A-D).
- Search area ~30 cm2 around zone; cumulative distance 30-300 cm (100-1000 body lengths) before reaching arena edge (Fig 1J). Excursions: seconds/few cm up to minutes/hundreds of BL without any light pulse. Counts of revisits FIG-ONLY (log axes; rings 5.67/7.09 mm).
- Which neurons (activation): Gr43a (fructose) YES; Gr5a (sugar) YES, equal to Gr43a (so peripheral taste is enough; pharyngeal not required); Or42b (ACV odor) only after 7 days starvation; NPF neurons only after 7-day starvation; ppk28 (water) only if dry-starved; Ir76b (amino acid) no real search; Orco, Or59b, PAM R58E02 no. n=11-25 per group.
- Flies recentre on a new zone, switch between zones; search works in darkness and in a constrained grid maze (Fig 3) and tethered on a ball (Fig 4).
Behbahani 2021 (read, PMC8551043, first 100k chars): Gr5a>CsChrimson, 1 s pulse, food zone 2.6 body lengths, 15 s refractory; 40 min activation + 10 min post. Post-activation search lasts 1-2 min up to the full 5 min; post-stimulus runs average 15.1 BL; during activation excursions ~5 BL. Flies re-zero their integrator at the patch CENTRE (centre-to-reversal model). 24-40 h wet-starved + up to 150 min dry-starved. Two-/three-food spacing 4.5-13 BL.
Goldschmidt 2026 (abstract only): search range widens over time as satiety rises; starvation sets the range; a generative model with a change in locomotor pattern after eating explains repeated returns but NOT direct returns from far away; silencing compass system or olfaction had little effect; hygrosensation silencing reduced long trips with return. Optogenetic sugar-neuron search lacks these dynamics.
Kim & Dickinson 2017 Curr Biol 27:2227 (only abstract-level via secondary sources): hungry flies in ring-shaped channels/arenas keep searching near a fictive or real food spot with visual/olfactory/pheromone cues removed; if food moved, they search at old spot; interpreted as odometry + compass. Arena size, drop volume, durations: UNVERIFIED (dataset page lacks them).

### Neural mechanism: what is known
- Trigger side (Corfas): sugar-sensing taste (Gr5a/Gr43a) is sufficient; other classes only when extra hungry. Convergent path is not mapped.
- Compass side: EPG/ellipsoid-body heading neurons are the proposed compass (Corfas and Behbahani discussion; the central complex is proposed, not tested).
- Vector computation (known, but for travel direction, not food memory): Lyu, Abbott, Maimon 2022 Nature 601:92 and Lu, Behbahani... Dickinson... Wilson 2022 Nature 601:98 (abstracts via search only; not read in full): PFNd/PFNv neurons combine heading + body-frame translation and converge on hDeltaB in fan-shaped body, giving world-centred travel direction; four-axis vector sum. Integration over time of this signal into a home/food vector is a hypothesis.
- Hulse et al. 2021 eLife connectome (via search snippet): proposes a home vector stored downstream of the four-vector basis, read out by PFL2/PFL3 steering neurons. HYPOTHESIS.
- bioRxiv Dec 2025 (snippet only): PFL1 transform allocentric vector into egocentric; suggested use for a home or recent-food vector. UNVERIFIED.
- PLAIN STATEMENT: The memory store for the food location is NOT identified. Behbahani 2021 says central complex is likely but that cell types and odometry encoding are untested; Goldschmidt 2026 silencing compass gave little effect, so even the compass dependence of the search is uncertain. Nobody has recorded a food-vector in any neuron class (I found none). Odometry source (proprioception vs efference copy) unknown.

## 3. Implications for the simulation (my reading, not from papers)
- Hunger: real, quantified mechanism = ORN->PN gain up in DM1/DM2/DM4 (and DM5 aversion threshold up), plateau at ~4 h, fed vs 16-24 h. Can implement as a multiplier on Poisson drive/weights of Or42b/Or22a/Or59b ORNs (up) and Or85a/VM2/VA3 ORNs (down). The multiplier value is NOT in text; must read figure bars (Root Fig 1C,4C; Ko Fig 2/4) or fit so DM1 dF/F matches. Also MB route (Tsao) needs MBON/DAN reweighting; weights not quantified.
- Local search: only the behaviour is measurable (radius ~5-13 mm in 3 min; 1-5 min post-feeding; 24-40 h starvation; returns; recentering). The circuit is hypothetical; implementing it with FlyWire hDeltaB/PFN/PFL is possible as a connectome-based test but the stored-vector claim is a hypothesis. By the owner's rule this is a candidate for the "approved stand-in" decision, to be flagged as such.
