**Yes, wind direction reaches the lateral accessory lobe (LAL) outside the fan-shaped body.** Okubo recorded it directly in WL-L neurons. **For the 16 model types, wind-direction and odor recordings were NOT FOUND.** Three have measured relationships to steering: DNa11 during walking, DNa15 during flight, and DNp15 during visual course correction. I found no experiment tracing a vinegar-gated wind signal through the proposed route to those neurons. [Okubo, Figs. 7–8](https://pmc.ncbi.nlm.nih.gov/articles/PMC7507644/)

### Cell identities and measurements

I checked the official MaleCNS v1.0 annotation rows, FlyWire annotations, hemibrain and MANC mappings, FlyBase, Virtual Fly Brain, PubMed/PMC, bioRxiv and the linked data repositories. For **each type in the table**, both a wind/odor/turn recording and a turning activation/silencing result were **NOT FOUND**. [MaleCNS v1.0](https://male-cns.janelia.org/download/) · [FlyWire annotations](https://github.com/flyconnectome/flywire_annotations)

| MaleCNS type | Verified names or mappings |
|---|---|
| SAD005 | Hemibrain SAD005. FlyWire joint label `SAD005,SAD006`. |
| SAD006 | Hemibrain SAD006. FlyWire `SAD005,SAD006` and SAD007d. |
| SAD007 | Hemibrain SAD007. FlyWire SAD007a, SAD007b, SAD007c. |
| SAD008 | Hemibrain SAD008. FlyWire SAD008a, SAD008b, SAD008c. |
| DNge123 | FlyWire DNge123, MANC DNfl012. |
| CB0244, CB0356 | Same respective FlyWire names. Additional aliases **NOT FOUND**. |
| GNG494 | FlyWire CB0603. |
| LAL018 | LAL018 in FlyWire and hemibrain. Feng’s odor-offset perturbation targeted **LAL013**. |
| PS018_a | FlyWire PS018a, hemibrain PS018. Ros Fig. 5 includes PS018 anatomically. |
| AN03A008 | MANC AN03A008, Cachero vPr-j. |
| SIP022 | FlyWire/hemibrain SIP022. aSP-d and aSP13 are broader historical labels. Assigning dopamine-neuron courtship results to SIP022 is unsupported. [Cachero](https://pmc.ncbi.nlm.nih.gov/articles/PMC2957842/) |
| DNa16 | FlyWire/MANC DNa16, hemibrain PS014, historical DNut055. Its proposed head-turn function remains untested. [FlyBase](https://flybase.org/cgi-bin/cvreport.pl?childdepth=2&cvterm=FBbt%3A20011335) |

**DNa11** is hemibrain VES008 and FlyWire/MANC DNa11. In walking flies, bilateral calcium differences tracked angular velocity. The raw fluorescence filter peaked at **+40 ms**, with **0.73 s** decay, in six flies (2026 preprint, Fig. 5g–j). Unilateral activation elicited ipsilateral turns exceeding **200°/s** (26 unilateral, 25 unlabelled controls, Fig. 2c). Silencing blocked LAL013-evoked turning, while unilateral silencing produced no detectable spontaneous turning bias. Data and code are available on request. [Feng et al., revised preprint](https://doi.org/10.1101/2024.06.27.601106)

**DNa15** is AX/DNaX, former FlyWire DNae014, hemibrain PS017 and historical DNut038. In tethered flight, peak calcium and wing-stroke asymmetry shared **66.1%** of variance across spontaneous and looming-evoked turns (13 flies, Schnell Fig. 1G). Unilateral activation elicited ipsilateral saccades. Ablation increased the maximum inter-saccade interval per two-minute trial from **13.2 ± 4.9 s** to **33.1 ± 15.2 s** (22 control, 23 ablated flies, Ros Fig. 4H). Bilateral activation also elicited free-flight turns (20 flies, 1,525 traces, Buchsbaum Fig. 4). [FlyBase](https://flybase.org/cgi-bin/cvreport.pl?childdepth=2&cvterm=FBbt%3A20011334) · [Schnell](https://pmc.ncbi.nlm.nih.gov/articles/PMC6309624/) · [Dryad, 234.17 MB, CC0](https://doi.org/10.5061/dryad.n7v41) · [Ros](https://pmc.ncbi.nlm.nih.gov/articles/PMC10872223/) · [Mendeley, 95.74 MB, CC BY 4.0](https://doi.org/10.17632/wx3v67wb3w.1) · [Buchsbaum](https://doi.org/10.1016/j.cub.2024.12.001) · [Edmond, 46.10 GB, CC BY 4.0](https://doi.org/10.17617/3.U13LNZ)

**DNp15** is Namiki DNp15/Suver DNHS1. Immobilized-fly calcium imaging gave a translation-versus-yaw discrimination index of **−0.64 ± 0.25** (mean ± SD calculated from seven ROIs, six flies, Fig. 1h). Unilateral silencing biased walking toward the intact side. Unweighted Fig. 7d means were **+1.04 ± 3.48°/mm** for left silencing and **−0.31 ± 1.21°/mm** for right silencing (22 and 19 numeric fly values, positive rightward). The left–right comparison gave *p*=0.00213. Each unilateral comparison with intact controls was nonsignificant. [Erginkaya 2025](https://doi.org/10.1038/s41593-025-01948-9) · [Fig. 7 workbook, 14 KB](https://pmc-oa-opendata.s3.amazonaws.com/PMC12148931.1/41593_2025_1948_MOESM12_ESM.xlsx) · [Full data, 23.53 GB, CC BY 4.0](https://doi.org/10.5281/zenodo.14967806)

### What reaches the LAL, and what changes it?

WL-L (putative hemibrain **LAL138**) projects from wedge to contralateral LAL. Baseline firing was **31 ± 12.6 spikes/s** (SD, 11 neurons). Contralateral 60° wind increased firing and ipsilateral 60° wind suppressed it. Raw data are available on request. Suver’s WPNs instead project toward antler/superior clamp (putative **LHPV6q1**, Fig. 4, 18 cells/17 flies). I cross-matched all 14 APN2 IDs in Nunn’s 2026 Table 3: ten are FlyWire CB1125 and four SAD003. Their flight-state physiology cannot supply SAD005–008 parameters. No listed-type match to APN3 or B1/APN1 surfaced. [Okubo](https://pmc.ncbi.nlm.nih.gov/articles/PMC7507644/) · [Hulse](https://elifesciences.org/articles/66039) · [Suver data, 9.48 GB, CC0](https://doi.org/10.5061/dryad.k06kh8f) · [Nunn](https://pmc.ncbi.nlm.nih.gov/articles/PMC13131640/)

Currier Fig. 5C found directional LNa/LNOa calcium responses with no significant effect of 10% vinegar. Matheson decoded wind side from LNa (five flies, *p*=0.00053) and found odor-gated directionality in **FB hΔC**. Hunger strengthened UpWiN-evoked **behavior** (Aso Fig. 6A, 14 fed/16 starved). Walking- or hunger-dependent changes in **WL-L wind tuning** were **NOT FOUND**. Jayaram measured behavioral timing, Zolin mushroom-body dopamine, Tschida dopaminergic DNs and Rayshubskiy DNa01/02. None establishes the proposed sensory-to-steering connection. [Currier](https://elifesciences.org/articles/61510) · [Matheson data, 1.99 GB, CC0](https://doi.org/10.5061/dryad.qnk98sfj1) · [Aso](https://elifesciences.org/articles/85756) · [Jayaram](https://pubmed.ncbi.nlm.nih.gov/37167321/) · [Zolin](https://doi.org/10.1038/s41593-021-00929-y) · [Tschida](https://pmc.ncbi.nlm.nih.gov/articles/PMC4393157/) · [Rayshubskiy](https://pmc.ncbi.nlm.nih.gov/articles/PMC12279373/)

### Ranked targets for the walking model

1. **DNa11 walking-turn calcium timing**, comparing model output in fluorescence units.
2. **DNa11 unilateral activation**, ipsilateral angular velocity under matched stimulation.
3. **DNp15 unilateral silencing**, mirrored walking-path deviation under visual feedback.
4. **WL-L wind-angle firing**, applied only to independently identified WL-L neurons.