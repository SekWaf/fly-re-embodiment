# Upstream and scientific audit

Checked 2026-10-12. This project tests connectome-constrained neural computation coupled to a simulated body. It does not establish that wiring alone recovers the fly's behavior, and it does not implement the full biological motor hierarchy.

## Pinned sources

| Source | Inspected version | What is reusable | Boundary |
|---|---|---|---|
| [FlyGym](https://github.com/NeLy-EPFL/flygym/releases/tag/v2.1.0) | installed `2.1.0`, release SHA `ca65a510c2afe6ac61c51df4f274c8d190c2f95f`; current main inspected at `38c8ec61034cd59bc5ba0de20688d4a3c0000d60` | NeuroMechFly body; native `Simulation` composition; bundled `HybridTurningController` | 2.x API, not Gymnasium 1.x; published body controller is not biological VNC |
| [MuJoCo](https://github.com/google-deepmind/mujoco/releases/tag/3.9.0) | installed `3.9.0`, constrained by FlyGym | CPU rigid-body dynamics and rendering | Local CPU evidence only; no RTX 5090 benchmark |
| [Brian2](https://brian2.readthedocs.io/) | installed `2.10.1` | Stateful runtime, exact linear subthreshold integration and delayed synapses | NumPy CPU backend, not CUDA standalone |
| [Eon fly-brain](https://github.com/eonsystemspbc/fly-brain/tree/a3db62f9436074e485c0278290c2164ed6150808) | `a3db62f9436074e485c0278290c2164ed6150808` | Real v783 data; Brian2/CUDA/PyTorch/NEST benchmark implementations | Benchmark trials do not constitute a persistent embodied controller |
| [Shiu brain model](https://github.com/philshiu/Drosophila_brain_model/tree/91bdd1e7dcf193f3e7ca5a8933497fcef63b7960) | `91bdd1e7dcf193f3e7ca5a8933497fcef63b7960` | Published LIF formulation and explicit Figure 5 JON/readout lists | Notebook defaults to FlyWire v630; old root IDs must be checked before v783 use |
| [FlyWire annotations](https://github.com/flyconnectome/flywire_annotations/tree/a83b2776d60d5764cef36b927f5f9679c16c47a2) | `a83b2776d60d5764cef36b927f5f9679c16c47a2` | Type, side, neurotransmitter, lineage and v783 root IDs | Annotation revisions are distinct from segmentation versions; this is newer than the 2024 paper's annotation release |
| [BANC-project](https://github.com/htem/BANC-project/tree/e31a2e26b9937dca72e5ca1c1960df6454d76114) | `e31a2e26b9937dca72e5ca1c1960df6454d76114` | Brain/VNC metadata, analysis scripts and public connectivity-product index | Different specimen and namespace from FAFB/FlyWire; no body controller |

BANC was cloned into `~/.cache/fly-reembodiment/upstream/BANC-project` and its metadata was read locally. Eon Git transport failed in this session; its selected source files and data were retrieved through pinned GitHub raw/API URLs outside this repository. A downloaded source snapshot must not be described as a successful Git clone. File hashes are in [data/README.md](../data/README.md).

## What Eon's embodied demonstration actually claims

Eon's [March 10 technical account](https://eon.systems/updates/embodied-brain-emulation) describes a Shiu-derived LIF brain with a small descending-neuron readout, NeuroMechFly biomechanics, and existing body controllers trained by imitation. Its brain/body synchronization interval is 15 ms. DNa01/DNa02 provide steering, oDN1 forward drive, aDNs grooming, and MN9 feeding. Sensory and motor gains were chosen by hand. Vision was connected but did not substantially affect the demonstrated behavior; embodied escape was not implemented. The authors explicitly describe missing internal state, plasticity and detailed neural dynamics, and do not claim recovery of the complete repertoire from structure alone.

Accordingly, this repository reuses the neural model and real connectivity but does not import an imitation/RL policy. Any CPG, joint trajectory, sensory encoder or DN-to-action gain used here is an explicitly engineered interface. A plausible animation cannot validate the omitted VNC or muscle physiology.

## Neural implementation boundary

The Eon reference [`code/run_brian2_cuda.py`](https://github.com/eonsystemspbc/fly-brain/blob/a3db62f9436074e485c0278290c2164ed6150808/code/run_brian2_cuda.py) provides the relevant equations and parameters: resting/reset voltage −52 mV, threshold −45 mV, membrane time constant 20 ms, synaptic decay 5 ms, ordinary refractory period 2.2 ms, delay 1.8 ms and signed-count gain 0.275 mV. External stimulation adds 250 times that gain to voltage; stimulated neurons have zero refractory period.

Our adapter uses a persistent Brian2 `Network`, dynamic per-neuron Poisson drive, and interval spike counts. It preserves the state between coupling steps. This is an adaptation, not an assertion of bitwise reproduction of Eon's benchmark: input scheduling/RNG consumption and silencing semantics differ. Eon zeros outgoing weights for silencing; this project deliberately suppresses the selected cells' spikes and zeros incident weights. When a stimulus rate becomes zero, this adapter restores that cell's 2.2 ms refractory period; Eon's fixed stimulated-cell list retains zero refractory period. The upstream reset's unused `w = 0` is omitted.

An independent numerical check constructed the canonical Brian2 equations with Eon's `PoissonInput` on the same real 273-neuron/6,440-edge graph. With deterministic `p=1` input for 20 ms, every neuron voltage and synaptic state matched the adapter exactly (maximum voltage difference 0 mV), and all seven readout spike counts matched. The 10,000 Hz input was solely a scheduler/integration test, not a biological stimulus. This does not establish stochastic, whole-brain or physiological equivalence.

The reproducible [reference script](../scripts/check_reference_parity.py) uses explicit canonical constants and reconstructs edges independently from root endpoints and `Excitatory * Connectivity`, rather than reading the adapter's private state or parameters. `--verify-data` additionally audits every source row's root/index and signed-product correspondence. The first saved receipt is [runs/parity.json](../runs/parity.json); it includes source/script/adapter hashes and package versions. An existing output path is rejected, so use a fresh filename for a new run:

```sh
.venv/bin/python scripts/check_reference_parity.py \
  --dataset ~/.cache/fly-reembodiment/data/flywire-v783 \
  --circuit configs/circuits/grooming_ce_v783.json \
  --output runs/parity-new.json --verify-data
```

The scalar signed-count matrix is a model assumption, not measured synaptic conductance. Predicted neurotransmitter class alone cannot capture receptor-specific signs, neuromodulation, gap junctions, dendritic computations or muscle dynamics. See [Shiu et al. 2024](https://doi.org/10.1038/s41586-024-07763-9) and [Eckstein et al. 2024](https://doi.org/10.1016/j.cell.2024.03.016).

## BANC readiness and exact-ID traps

BANC now provides a connected adult female brain and ventral nerve cord; therefore it is a credible route toward testing actual downstream motor circuits. Its publication is [Bates et al. 2026](https://doi.org/10.1038/s41586-026-10735-w), with the citable [v888 deposit](https://doi.org/10.7910/DVN/7WTH1N). The Git repository contains figure-analysis code, not a neuronal-dynamics or biomechanics package. Large edgelists/synapse tables are separate downloads.

Local inspection found:

- The bundled `data/meta/banc_888_meta_20260521.parquet` contains **188,508 rows and 165 columns**, including glia, non-neurons and unclassified segments. This is not the same file as the documented deposited metadata feather (188,162 rows/79 columns). Raw metadata row count is not a neuron count.
- The table has 31,682 rows with region `ventral_nerve_cord`, and 805 rows with super-class `motor`; neither count proves that every neuron is proofread, that every muscle is mapped, or that all required sensorimotor circuits are complete.
- Use **`banc_888_id`/`root_888` for v888 joins**, after checking equality. In this snapshot, `root_id` sometimes differs: left DNg97 has `banc_888_id="720575941519464046"` and `root_id="720575941647118024"`. Never assume these columns are interchangeable.
- `fafb_match` contains a cross-specimen root-ID match in the inspected table, despite prose documentation describing it as a confidence flag. A nearest NBLAST candidate is weaker evidence than a curated match; for some aDN1/aBN1 cells those fields disagree. Inspect actual columns and matching status.
- Hemilineage names such as `MX3`, `WEDd1` and `MX12__prim` denote developmental groups, **not unique cells**. Neither lineage labels nor type names may be used as numeric connection endpoints.

The [v3 edgelist specification](https://github.com/htem/BANC-project/blob/e31a2e26b9937dca72e5ca1c1960df6454d76114/manuscript/print/dataverse/documentation/banc_888_edgelist_simple_v3.md) lists 13,507,098 directed pairs (`pre`, `post`, `count`, `norm`, `post_count`, `pre_count`) and a 359,161,658-byte feather. It uses a synapse-size threshold of 10 voxels, excludes autapses, and is recommended upstream for new work. The paper's quantitative analyses use v2. Detection version, root-ID materialization and annotation version must all be pinned separately. This session inspected the metadata/schema; it did not download or simulate BANC connectivity.

For a BANC controller, next validate sensory→interneuron→motor paths within this single specimen, transmitter/receptor assumptions, muscle targets and sign conventions. Merely joining FlyWire brain outputs to BANC motor neurons by name would add an unvalidated cross-specimen interface.

## Licenses are separate objects

- Installed FlyGym 2.1.0 and MuJoCo 3.9.0 declare **Apache-2.0**; Brian2 2.10.1 declares **CECILL-2.1**, verified from each installed distribution's METADATA. This project's original/adapted code is GPL-3.0-or-later. Dependencies retain their own licenses. FlyGym's [NeuroMechFly v2 paper](https://doi.org/10.1038/s41592-024-02497-y) should be cited for the body/controller foundation.
- Eon declares **GPL-2.0-or-later** for its code, with the Shiu `code/paper-phil-drosophila/` materials retaining **MIT**. This declaration is not a relicensing of FlyWire data.
- BANC's `README.md`, `DESCRIPTION` and `.zenodo.json` declare **CC BY 4.0** for repository code; its README also declares CC BY 4.0 for the Dataverse data. Companion code archives may have separate licenses. The Dataverse API returned 403 in this session, so its license declaration was verified through upstream, not independently through that API.
- FlyWire's current [public-release guidelines](https://flywire.ai/guidelines) state **CC BY-NC 4.0**, whereas the verified Zenodo APIs for [record 10676866](https://zenodo.org/api/records/10676866) and [record 10877326](https://zenodo.org/api/records/10877326) return `metadata.license.id="cc-by-4.0"`. This is an unresolved source-level discrepancy; neither the mirror nor this project resolves it by relabeling the files. Retain both notices and identify the exact source. Do not infer data rights from Eon's GPL or Shiu's MIT license. The pinned annotation repository has no separate top-level LICENSE file; cite its version and contributing publications rather than inventing a license grant.

The [official FlyWire connectivity deposit](https://doi.org/10.5281/zenodo.10676866) and [Schlegel supplemental deposit](https://doi.org/10.5281/zenodo.10877326) are useful provenance anchors. Published-paper licensing, dataset licensing and implementation licensing should remain distinct.
