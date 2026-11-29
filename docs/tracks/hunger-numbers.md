# Hunger and olfactory transmission: measured numbers

Sources: Root et al. 2011 Cell (PMC3073827), Ko et al. 2015 eLife (PMC4531282).
Method: figure JPGs downloaded from PMC, viewed and cropped/zoomed by me; all values below are READ BY EYE from axes unless marked "text".
Reading uncertainty: about +-3 dF/F units on the 0-120 (PN) and 0-100 (ORN) axes; ratios built from values under ~15 are +-0.2 or worse.
Root Fig 1/4 starvation: 17-24 h (text). PN imaging: GH146-Gal4 > GCaMP. ORN-terminal imaging: Or83b(Orco)-Gal4 > GCaMP.
Concentrations in Fig 1C/4C: 5 points, about 0.05, 0.1, 0.2, 0.4, 0.8 % SV cider vinegar (tick labels coarse; exact values UNVERIFIED).
Units: peak dF/F in percent.

## Root 2011 Fig 1C: PN dendrites, peak dF/F, fed -> starved (ratio starved/fed)
| glom | 0.05 | 0.1 | 0.2 | 0.4 | 0.8 |
|---|---|---|---|---|---|
| DM1 | 46->78 (1.7) | 68->105 (1.5) | 81->114 (1.4) | 89->115 (1.3) | 92->116 (1.26) |
| DM4 | 16->50 (3.1) | 29->63 (2.2) | 37->66 (1.8) | 39->73 (1.9) | 46->78 (1.7) |
| DM2 | 32->43 (1.3, ns) | 64->83 (1.3) | 81->104 (1.28) | 85->104 (1.22) | 83->101 (1.22) |
| VM2 | 30->7 (0.23) | 62->27 (0.44) | 82->62 (0.76, ns) | 95->87 (0.92, ns) | 95->90 (0.95, ns) |
| VA3 | 8->0 (~0) | 24->0 (~0) | 56->4 (0.07) | 76->19 (0.25) | 85->41 (0.48) |
KEY: starvation is NOT a uniform gain. DM1, DM4, DM2 go UP; VM2 and VA3 go DOWN (VA3 nearly abolished at low/mid dose).

## Root 2011 Fig 1E: single-odorant PN peak dF/F, fed -> starved (bars, +-4)
- Ethyl acetate 1% SV: DM1 73 -> 115 (1.6, p<0.01); DM4 14 -> 40 (2.9, p<0.05)
- Ethyl hexanoate 0.1%: DM2 73 -> 128 (1.75, p<0.05); VM2 17 -> 30 (ns)
- 2-phenylethanol 0.5%: VA3 98 -> 92 (ns). 3-heptanol 0.1%: VM2 95 -> 102 (ns).
With isolated odours VA3/VM2 do NOT decrease; the vinegar-evoked VM2/VA3 decrease may therefore be lateral/inter-glomerular (authors' reasoning, text, qualitative).

## Root 2011 Fig 4C: ORN axon terminals, peak dF/F, control fed -> control starved (ratio)
| glom | 0.05 | 0.1 | 0.2 | 0.4 | 0.8 |
|---|---|---|---|---|---|
| DM1 | 33->58 (1.76) | 45->70 (1.56) | 62->83 (1.34) | 75->96 (1.28) | 75->103 (1.37) |
| DM4 | 17->38 (2.2) | 28->50 (1.8) | 38->59 (1.55) | 43->70 (1.6) | 47->77 (1.6) |
| DM2 | 32->51 (1.6) | 48->66 (1.4) | 58->80 (1.4) | 70->88 (1.26) | 74->91 (1.23) |
| VM2 | 33->8 (0.24) | 52->20 (0.38) | 71->52 (0.73) | 76->76 (1.0) | 81->86 (1.06) |
| VA3 | 1->2 | 5->10 | 12->22 | 32->38 | 50->53 (~1.05; all ns) |
Significant (p<0.05, asterisks): DM1, DM4, DM2 at all concentrations (up); VM2 at 0.05 and 0.1 (down); VA3 none.
sNPF-RNAi in ORNs: starved ~= fed ~= control fed in every glomerulus (effect abolished; e.g. DM1 0.8: sNPFi starved ~80 vs fed ~88).
So at ORN terminals: DM1/DM4/DM2 up about 1.2-2.2x (largest at low dose, ~1.25-1.4 near saturation); VM2 down at LOW dose only (0.25-0.4x); VA3 unchanged. The VM2 low-dose decrease also disappears with sNPFi, so it needs sNPF signalling too (mechanism not explained).

## Root 2011 Fig 4D-G: exogenous sNPF 10 uM on nerve-stimulated ORN terminals
- Fig 4F, DM1: fed about -3% (ns); starved +41% (+-7, p<0.001).
- Fig 4G, % increase in starved flies: DM1 +40 (***), DM4 +28 (**), DM2 +20 (*), VM2 +2.5 (ns), VA3 -3 (ns).
Direct receptor-gain measure: starved DM1/DM4/DM2 terminals respond 1.4x / 1.28x / 1.2x to sNPF; fed ~1.0x (receptor absent when fed).

## Root 2011 Fig 2: time course (DM1 PN dF/F to olfactory-nerve electrical stimulation, 4 pulses 100 Hz; normalised to 0 h)
- Fig 2D: 0 h 1.0; 1 h 1.29 (+-0.19, ns); 2 h 1.6 (*); 4 h 1.70 (+-0.18, *); 12 h 1.70 (*). Plateau by ~4 h.
  My simple fit (not from paper): gain = 1 + 0.7*(1 - exp(-t/1.2 h)) -> 1.30 at 1 h, 1.56 at 2 h, 1.67 at 4 h.
- Fig 2E: food finding normalised to fed: 0 h 1.0; ~1.5 h 2.2 (+-0.7, ns); 4 h 4.0 (**); 12 h 3.7 (*).
- Fig 2B: % of flies finding 1% cider vinegar within 10 min: starved ~24, fed ~6 (n=53-102).
Caveat: electrical stimulation, DM1 only, not odour.

## Root 2011 Fig 6 (sNPFR1 overexpression in Or42b, FED flies)
- Fig 6A (numeric): DM1 ORN terminal peak dF/F to 0.2% SV vinegar: control ~43 (+-4), Or42b>sNPFR1 ~79 (+-14), ratio ~1.8 (p<0.05). The receptor level alone reproduces a starved-like DM1 gain in fed flies.
- Fig 6C: sNPF peptide overexpression in fed flies: PN DM1 ~76 vs ~75, no change (peptide present in fed state; receptor is limiting).
- Fig 6B is BEHAVIOUR (not amplitude): % finding food at 10 min: sNPFR1-OE ~19, NachBac-OE ~22, controls 5-9. Fig 6D (sNPF-OE): no change (~9 vs 8-9).

## Ko 2015 eLife: PN dendrites (GH146-LexA > GCaMP), cider vinegar, starved vs fed
Fig 2C DM1 (x axis %SV, points approx 0.2, 0.6, 2, then up to ~80):
- 0.2%: fed 85 -> starved 113 (1.33, **)
- ~0.6%: fed 101 -> starved 128 (1.27, **)
- ~2%: fed 119 -> starved 132 (1.11, *)
- >=5%: fed ~115-122, starved ~113-130 (ratio ~1.0, ns). Gain shrinks with dose and vanishes at high concentration.
Fig 2C DM5 (aversive channel; points at 5, 10, 20, 40, 80 %SV), peak dF/F %:
- fed: 0 / 8 / 23.5 / 25 / 45; starved: 0 / 0 / 2 / 4 / 17.
- ratio: 0 at 10%, ~0.08 at 20%, ~0.15 at 40%, ~0.38 at 80% (p<0.01 to <0.001). Starvation SUPPRESSES DM5, 3-10x.
Fig 2B (80% SV, fed/starved, +-5): DM1 104/107, DM4 80/87, DP1m 68/70, DM2 113/117, DM3 79/71, VM2 95/97, VA2 94/72 (ns), VA3 42/58 (ns), DM5 57/26 (**, 0.46). Only DM5 changes at 80%.
Fig 2D: sNPFR knockdown in ORNs removes the DM1 effect; DTKR (tachykinin receptor) knockdown removes the DM5 suppression. So DM1 gain = sNPF/sNPFR, DM5 loss = tachykinin/DTKR in ORNs.
Fig 1B behaviour, appetitive index (% flies reaching odour source in 10 min), starved vs fed, by vinegar %: 0.5%: 21 vs 6 (*); 1%: 24 vs 6 (**); 5%: 45 vs 11 (***); 25%: 60 vs 19 (***); ~75%: 50 vs 19 (***); 100%: 40 vs 20 (*). Text: starved index rises 23 -> 60 over 0.5-25%, then declines.
Fig 1C: sNPFR knockdown in ORNs removes the difference at 0.5-1% (5-9 = fed level) but at 5% gives 31 and 25% gives 44 (still above fed 11/19). Fig 1D DTKR knockdown: ~starved at 0.5-1% (22-23), reduced at 5-25% (25, 27, 35). Fig 1E double knockdown: ~fed level (9, 16, 22 vs fed 6, 11, 19).

## Files downloaded to C:\Users\chese\.cache\fly-reembodiment\data\hunger\
root.html, root.txt (PMC page and text); root_nihms272219f1.jpg ... root_nihms272219f7.jpg (Root Figs 1-7, ~0.7 MB total); ko.html, ko.txt; ko_elife08298f001.jpg (Ko Fig 1), ko_elife08298f002.jpg (Ko Fig 2). Source: cdn.ncbi.nlm.nih.gov/pmc/blobs. All far under 100 MB.

## Not obtained / UNVERIFIED
- All numbers are eye-read; exact values are in Ko Fig 2 source data (elife08298s001.docx on eLife; NOT downloaded) but not for Root.
- Exact x-axis concentrations of Root Fig 1C/4C.
- Root Fig 2D error bars except the 1 h and 4 h points (estimated).
- Ko starvation duration (not checked). Root Figs 3, 5, 7 not read.

## Caveats for mapping calcium dF/F to synaptic release gain
1. GCaMP dF/F is a saturating, nonlinear readout of calcium: presynaptic in ORN terminals (Fig 4), postsynaptic dendritic in PNs (Fig 1). It is not vesicle release or PN spike rate. sNPF facilitates release; release depends steeply on presynaptic calcium (roughly 3rd-4th power), so a 1.3-1.8x terminal-calcium gain could mean a larger release gain, or a smaller PN gain if PN output saturates. No paper here measured PN firing or EPSC gain. Treat these ratios as an upper-ish bound on effective gain at threshold.
2. PN ratios (Fig 1C) are equal to or somewhat larger than ORN-terminal ratios (Fig 4C) for DM1/DM2/DM4 (DM4: PN 1.7-3.1 vs ORN 1.6-2.2), so a presynaptic gain on ORN output explains the PN change to first order.
3. Gain falls with concentration (DM1 ORN 1.76 -> ~1.3; PN 1.7 -> 1.26; Ko DM1 1.33 -> 1.0): largest near threshold. A constant multiplicative gain on ORN output would overstate the high-dose effect; a threshold-lowering / sublinear gain is closer to the data.
4. Vinegar is a mixture exciting many glomeruli; PN data include lateral inhibition. VM2/VA3 decreases in PNs may partly be lateral (Fig 1E single-odour data show none), though VM2 decreases at ORN terminals at low dose too.
5. DM5 suppression (Ko) is tachykinin/DTKR, not sNPF; a sNPF-only model lacks the aversive-channel suppression that matters at >=10% vinegar.
6. Ko RNA-seq: 34 GPCRs up in starved antennae (dopamine, 5-HT2A, GABA-B1); other modulation exists but is uncharacterised.
