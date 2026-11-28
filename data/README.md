# Biological data provenance

Raw connectomes and source checkouts remain outside Git, by default under `~/.cache/fly-reembodiment/`. Downloaded files are not synthetic placeholders. A missing or hash-mismatched file must fail explicitly. Small ID manifests and provenance records may be versioned; generated simulation output is not empirical fly data.

## Runtime FlyWire data

Source: [`eonsystemspbc/fly-brain@a3db62f9436074e485c0278290c2164ed6150808/data`](https://github.com/eonsystemspbc/fly-brain/tree/a3db62f9436074e485c0278290c2164ed6150808/data). Namespace: FAFB/FlyWire materialization **783**. Local directory: `~/.cache/fly-reembodiment/data/flywire-v783/`.

| File | Bytes | SHA-256 |
|---|---:|---|
| `2025_Completeness_783.csv` | 3,465,987 | `52b0ac6094cd32c546f8d4c341e094376f48f4e791f8db9b166de5dff8199ea4` |
| `2025_Connectivity_783.parquet` | 100,804,642 | `efeb23fb99098e9c390f6869969b2a121a2ee92c833cfc45ecb2c1d8e1af0347` |

The completeness CSV's first unnamed column contains **138,639 root IDs**, with `Completed` data. Its ordering defines indices into the connectivity table. The parquet has **15,091,983 rows, seven data columns** (plus a stored pandas index): `Presynaptic_ID`, `Postsynaptic_ID`, `Presynaptic_Index`, `Postsynaptic_Index`, `Connectivity`, `Excitatory`, and `Excitatory x Connectivity`. All seven are exact `int64`. Rows are directed neuron-pair entries, not 15 million individual neurons or independent synaptic locations. The runtime uses the provided signed count multiplied by the reference model's 0.275 mV gain; it does not infer new edges. Independent chunked inspection of every row found **zero root/index mismatches and zero signed-count product mismatches**; 9,059,302 edges have positive sign and 6,032,681 negative sign.

### Synaptic signs are inherited model data

`Excitatory` is +1 or -1 and is constant across each presynaptic neuron's outgoing
rows in this file. The adapter uses it unchanged; it does **not** infer signs
again from the newer annotation snapshot. This distinction matters: comparing
unique presynaptic roots to the pinned annotation's `top_nt` gave the counts below.
Missing table roots are not silently assigned a transmitter.

| Current annotation `top_nt` | Source sign -1 | Source sign +1 |
|---|---:|---:|
| acetylcholine | 1,719 | 84,162 |
| dopamine | 3 | 5,897 |
| gaba | 17,731 | 1,348 |
| glutamate | 21,863 | 2,941 |
| octopamine | 1 | 192 |
| serotonin | 9 | 2,127 |
| unmatched annotation | 7 | 5 |

Thus the supplied matrix is **not identical** to freshly applying a simple
cholinergic-positive/GABA-and-glutamate-negative rule to the current annotations.
Revised transmitter predictions or upstream preprocessing may explain differences;
their exact origin is not established here. Preserve the signed source matrix
for reproduction and treat re-signing as an explicit future sensitivity experiment.
Neither transmitter prediction nor a single sign per cell establishes actual
receptor-specific physiological synaptic effects.

Retain root IDs as decimal strings during configuration/JSON/CSV handling, or exact 64-bit integers inside a library that preserves them. Never pass them through floating point. Validate both the root list and index correspondence when importing another dataset; a familiar filename alone is insufficient.

## Audited annotations and circuit lists

| File/source | Version and local evidence |
|---|---|
| `Supplemental_file1_neuron_annotations.tsv` | [Pinned annotation commit](https://github.com/flyconnectome/flywire_annotations/blob/a83b2776d60d5764cef36b927f5f9679c16c47a2/supplemental_files/Supplemental_file1_neuron_annotations.tsv); 31,720,298 bytes; SHA-256 `b214970b55d2fbe0853bba536fdcb9e28730f4eb7ab06f600491df795da683cd`; cached as `~/.cache/fly-reembodiment/data/flywire_annotations.tsv` |
| Shiu `figures.ipynb` | [Commit 91bdd1e](https://github.com/philshiu/Drosophila_brain_model/blob/91bdd1e7dcf193f3e7ca5a8933497fcef63b7960/figures.ipynb); SHA-256 `33cd73c0b4b4a291c51b7bab639c4fa28978e49e111ff0d6adbca5687addb84c`; extracted string lists cached in `~/.cache/fly-reembodiment/data/shiu_grooming_ids.json` |
| Vinegar-odor steering manifest | [configs/circuits/olfactory_vinegar_v783.json](../configs/circuits/olfactory_vinegar_v783.json): ORN_DM1/ORN_VA2 inputs per antenna and DNa01/DNa02 steering readouts selected from the pinned annotation table above (hash recorded in the file). `brain/symmetry.py` and the olfactory scripts re-verify that hash before use; see [FOOD_SEEKING.md](../docs/FOOD_SEEKING.md) |
| Vision, taste and feeding manifest | [configs/circuits/senses_v783.json](../configs/circuits/senses_v783.json), written by `scripts/build_senses_manifest.py` from the pinned annotation table (hash checked): compound-eye photoreceptors (R1-6, R7, R8) per eye in three dorsal-to-ventral bands by `pos_y`, ocellar photoreceptors, sugar and water taste neurons, and MN9 (Shiu et al. 2024 root `720575940660219265`, type CB0701 in this release) as the feeding readout |
| Runnable grooming manifest | [configs/circuits/grooming_ce_v783.json](../configs/circuits/grooming_ce_v783.json); retains source provenance and the 69 v783-present historical CE inputs; see [CIRCUITS.md](../docs/CIRCUITS.md) for the excluded old root and annotation changes |

The annotation repository's [column documentation](https://github.com/flyconnectome/flywire_annotations/blob/a83b2776d60d5764cef36b927f5f9679c16c47a2/supplemental_files/README.md) explicitly says its roots are v783. Its current annotation revision is newer than the 2024 publication; pin the commit independently of `783`. Fetching today's `main` must not silently alter an archived experiment.

## BANC is an audited future source, not the runtime graph

The external clone is `~/.cache/fly-reembodiment/upstream/BANC-project`, commit `e31a2e26b9937dca72e5ca1c1960df6454d76114`. Its `data/meta/banc_888_meta_20260521.parquet` has SHA-256 `4dde2e6503e59a79e1e8f46e32687de09e8b595e5bd48f7353829fb713c9761a`, 188,508 rows and 165 columns. It was inspected, not used for neural simulation. BANC roots identify a different specimen; use the v888-specific identifier column and verified matching fields. Do not mix these roots into the FlyWire v783 index. See [UPSTREAM_AUDIT.md](../docs/UPSTREAM_AUDIT.md) for observed schema/version traps and public edgelist locations.

## Attribution and reuse notices

Code and biological data have separate licenses. Eon code declares GPL-2.0-or-later and its upstream Shiu paper code is MIT. [FlyWire public-release guidance](https://flywire.ai/guidelines) states **CC BY-NC 4.0**, but the verified [connectivity Zenodo API](https://zenodo.org/api/records/10676866) and [Schlegel Zenodo API](https://zenodo.org/api/records/10877326) each report `cc-by-4.0`. Preserve this discrepancy and the exact source rather than silently choosing a broader grant. Retain provenance/attribution with derived subgraphs; Eon's code license does not relicense these data. BANC's repository declares CC BY 4.0 for its code and deposited data, with companion-archive exceptions. No raw-data relicensing is claimed here.

Cite the methods and data actually used: [Dorkenwald et al. 2024](https://doi.org/10.1038/s41586-024-07558-y), [Schlegel et al. 2024](https://doi.org/10.1038/s41586-024-07686-5), [Eckstein et al. 2024](https://doi.org/10.1016/j.cell.2024.03.016), [Shiu et al. 2024](https://doi.org/10.1038/s41586-024-07763-9), and the [FlyWire v783 connectivity deposit](https://doi.org/10.5281/zenodo.10676866). The pinned newer annotation release additionally requests [Berg et al. 2026](https://doi.org/10.1016/j.cell.2026.08.015), [Tastekin et al. 2026](https://doi.org/10.1016/j.cell.2026.08.016) and the visual-system annotation publication named in its README. See the circuit document for behavior-specific primary references.
