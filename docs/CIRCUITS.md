# Versioned circuit identities and experiment choice

Audit date: 2026-10-12. All roots below are exact **string identifiers**, not JavaScript numbers, floating point values, lineage IDs or IDs from another connectome. Segmentation namespace: **FAFB/FlyWire v783**. The annotation snapshot is [`flyconnectome/flywire_annotations@a83b277`](https://github.com/flyconnectome/flywire_annotations/blob/a83b2776d60d5764cef36b927f5f9679c16c47a2/supplemental_files/Supplemental_file1_neuron_annotations.tsv).

## Audited readouts

| Biological name | Current type | Side in annotation | v783 root ID | Evidence |
|---|---|---|---|---|
| DNa01 | DNa01 | left | `"720575940627787609"` | Primary EM methods + annotation |
| DNa01 | DNa01 | right | `"720575940644438551"` | Primary EM methods + annotation |
| DNa02 | DNa02 | left | `"720575940629327659"` | Primary EM methods + annotation |
| DNa02 | DNa02 | right | `"720575940604737708"` | Primary EM methods + annotation |
| oDN1 | DNg97; historical DNxl054 | left | `"720575940626730883"` | Published alias + exact type/side annotation |
| oDN1 | DNg97; historical DNxl054 | right | `"720575940620300308"` | Published alias + exact type/side annotation |
| aDN1 | DNg62; historical DNge197 | left | `"720575940624319124"` | Braun v630 identity + v783 type/side membership |
| aDN1 | DNg62; historical DNge197 | right | `"720575940616185531"` | Braun/Shiu identity + v783 type/side membership |
| aBN1 | SAD093 | left | `"720575940630907434"` | Shiu Figure 5 notebook + v783 annotation |
| SAD093 opposite-side type counterpart | SAD093 | right | `"720575940642666971"` | v783 type/side annotation; not the notebook's tested aBN1 cell |
| aDN2 | DNge078 | right | `"720575940629806974"` | Braun/Shiu identity + v783 type/side membership |
| DNge078 opposite-side type counterpart | DNge078 | left | `"720575940636308075"` | v783 type/side annotation; old-root continuity unresolved |

DNa01/DNa02 IDs are explicitly stated in the primary [steering paper's EM methods](https://elifesciences.org/articles/102230) ([DOI](https://doi.org/10.7554/eLife.102230)). DNa02 responds more transiently and predicts fast ipsilateral steering more directly; the bilateral population difference is informative. DNa01 and DNa02 have different inputs/targets. Arbitrary left/right gains are engineering parameters, not published joint-torque laws. The paper also warns that hemibrain v1.2.1's historical DNa01 identification was incorrect. Preserve species/sex/specimen/version boundaries.

oDN1 promotes walking; it is **not a stop neuron**. [Sapkal et al. 2024](https://doi.org/10.1038/s41586-024-07854-7) found that activation of oDN1/BDN2 can induce walking, while oDN1 silencing alone did not reduce spontaneous forward velocity in their assay. Their [2026 primary preprint](https://doi.org/10.64898/2026.04.29.721658) explicitly names DNg97 (oDN1), corroborated by [FlyBase FBbt:20007470](https://flybase.org/cgi-bin/cvreport.pl?id=FBbt%3A20007470). This supports the type-to-ID mapping, not a universal forward-speed decoder.

[Braun et al. 2024](https://doi.org/10.1038/s41586-024-07523-9) methods identify aDN1/aDN2 using community labels and morphological confirmation. Their aDN2 left v630 ID `"720575940624220925"` is absent from the current v783 annotation; do not silently replace it with the current left DNge078 root. Also, Shiu's variable `id_DN2_l` refers to `"720575940629806974"`, whose current annotation side is **right**. We follow the annotation, not the variable suffix. Soma/nerve side is not automatically the side of motor effect.

## First genuine sensory→neural-output experiment: antennal grooming

The biological pathway is Johnston's-organ mechanosensory neurons (JONs) → antennal brain interneurons including aBN1/aBN2 → antennal descending neurons. [Hampel et al. 2015](https://doi.org/10.7554/eLife.08758) established the grooming command circuit; [Hampel et al. 2020](https://doi.org/10.7554/eLife.59976) separated relevant mechanosensory subpopulations. [Shiu et al. 2024, Figure 5](https://doi.org/10.1038/s41586-024-07763-9) tested the connectome model against this circuit and distinguished JO subtype effects. These are stronger starting constraints than guessing that arbitrary leg touch must drive a steering DN.

Exact stimulus membership comes from Shiu's [`figures.ipynb`](https://github.com/philshiu/Drosophila_brain_model/blob/91bdd1e7dcf193f3e7ca5a8933497fcef63b7960/figures.ipynb), parsed as literals without executing it. Counts verified against the loaded v783 completeness CSV and the official annotation:

| Original notebook group | Listed | Present in v783 | Current annotation observation |
|---|---:|---:|---|
| `neu_JON_CE` | 70 | 69 | All retained cells sensory, left; C/E subdivisions |
| `neu_JON_F` | 60 | 60 | Left; predominantly F, with two currently labelled JO-unclear |
| `neu_JON_D_m` | 16 | 16 | Left; mixed current D/m/C/E subdivisions |
| Union | 146 | 145 | One stale root excluded, no invented replacement |

The excluded root is `"720575940626307902"`. The paper states 147 stimulated JONs, while this pinned notebook contains 146. We report the actual list, not a claimed exact reproduction of the original population. The annotation release also retyped JO neurons; historical group names describe the source list rather than an assertion that every current subtype is unchanged.

The pilot uses the **69 verified members of the historical CE group**, with aBN1 and bilateral aDN1 readouts. CE activation is the useful positive starting condition; F activation is a later subtype comparison, not interchangeable generic touch. The runnable ID manifest is [grooming_ce_v783.json](../configs/circuits/grooming_ce_v783.json). Selection takes these inputs, the declared aBN1/aDN1/DNge078/oDN1 readouts, and intermediate neurons on directed two-edge input-to-readout paths. It retains **273 real nodes and all 6,440 original induced edges** with their source signed counts. This is an output-conditioned small graph, not a complete or independently discovered grooming circuit. Omitted surrounding neurons and their input are an explicit boundary condition.

Preserve the same stimulus schedule, neural parameters, seed and motor decoder across intact, shuffled and silenced conditions. Measure aBN1/aDN1 firing, latency and loss of output under intervention before interpreting body motion. Direct aDN stimulation is a useful output-interface control, but is not evidence of sensory computation. A hand-designed foreleg motion gated by aDN spikes demonstrates an engineering connection; it does not reconstruct the biological downstream grooming motor program.

## Touch-withdrawal remains a priority gap

No exact, version-matched adult touch-withdrawal sensory→interneuron→motor circuit was established in this audit. Therefore no unknown touch root IDs or fabricated withdrawal wiring are supplied. Antennal displacement/virtual dust → JON is a stated sensory approximation; it must not be presented as arbitrary body-contact withdrawal.

The [2026 head mechanosensory connectome](https://doi.org/10.7554/eLife.108044.2) maps head bristle pathways and suggests descending routes for rapid avoidance-like actions, but that is insufficient to specify an identified withdrawal decoder. [Adult nociceptive escape work](https://pmc.ncbi.nlm.nih.gov/articles/PMC12636578/) distinguishes nociceptive abdominal multidendritic pathways from touch/proprioception; larval withdrawal results must not be transplanted into an adult connectome. A later experiment should use BANC/MANC sensory and motor identities plus directly supported behavior, or explicitly choose gustatory feeding as a separate behavior.
