# DNa02 input audit

**Observation, not a test.** The strongest direct excitatory input on each side is the ascending neuron **AN03A008**. Both copies fired zero spikes. AN04B003 is nearly silent and receives leg proprioceptive input in the graph. The VNC and leg receptors are present in the model, but the body supplies no leg proprioceptive or ordinary touch stimulus to them.

## Direct inputs and held-still firing

The left DNa02 is body 523769 and the right is 10360. Weights are signed synapse equivalents from the archived MaleCNS configuration. Acetylcholine is positive and GABA, glutamate and histamine are negative in this model. Edges require annotated endpoints and a mapped fast transmitter. PFL and LAL groups use prefixes in `type` or `flywireType`. Sensory includes `sensory_ascending`, and “other” includes visual projection and VNC intrinsic cells.

The two archives have identical spike counts across all cells for `walkmode-groups/off` and `walkmode-silence/off|none`. This gives **12 seeds (145–156)**, 4 s each, no wind, odor 0.044 and the 177 Hz × 2 mV hand-set DNa02 input. Rates exclude DNa02 itself and are per-cell means ± seed SD. Cells with a mean below 0.5 Hz account for **27,609 of 31,673 (87%)** of direct excitatory weight.

| Source group | Signed weight into left | Signed weight into right | Direct Hz left / right | Two-hop Hz left / right |
|---|---:|---:|---|---|
| Ascending neurons | +1,509 / −151 | +1,358 / −167 | .219±.111 / .230±.116 | .411±.099 / .722±.125 |
| Central complex PFL | +356 / 0 | +385 / 0 | .0035±.0081 / .0013±.0045 | .0026±.0073 / .0036±.0096 |
| LAL | +3,907 / −1,948 | +4,101 / −2,000 | .439±.154 / .387±.147 | .423±.154 / .431±.155 |
| Other descending | +1,703 / −140 | +1,644 / −133 | .937±.409 / .631±.285 | .670±.245 / 1.106±.210 |
| Sensory | +33 / 0 | +15 / 0 | 0±0 / 0±0 | 0±0 / 0±0 |
| Other | +8,389 / −5,618 | +8,273 / −5,905 | .418±.119 / .696±.079 | .345±.070 / .093±.022 |

| Major inputs averaging <0.5 Hz on both sides | Weight left / right | Cells left / right | Hz left / right |
|---|---:|---:|---|
| AN03A008 | +741 / +717 | 1 / 1 | 0±0 / 0±0 |
| AN04B003 (AN_IPS_GNG_7) | +425 / +339 | 3 / 3 | 0±0 / .035±.056 |
| PFL3 | +356 / +380 | 12 / 12 | .0035±.0081 / 0±0 |
| LAL018 | +244 / +319 | 1 / 1 | .479±.376 / .083±.163 |
| LAL179 (LAL179a annotation) | +286 / +304 | 2 / 4 | 0±0 / 0±0 |
| GNG521 (CB0441) | +311 / +229 | 1 / 1 | 0±0 / 0±0 |
| LLPC1 | +193 / +330 | 45 / 59 | 0±0 / 0±0 |

The strongest inhibitory types, PS049 (−492/−528) and PS059 (−476/−522), averaged 1.54±.68 / 2.35±.77 Hz and 6.21±2.37 / 3.14±1.00 Hz respectively.

LAL010 (+190/+167) also fired zero across all 12 seeds. It is a published relay from PFL3 to DNa02 in the steering circuit. [Rayshubskiy et al. 2025, Fig. 7C](https://pmc.ncbi.nlm.nih.gov/articles/PMC12279373/)

## Two synapses back

Traced the five largest direct types **per target side and sign**, multiplying the two weights on each cell-to-cell path before summing. Products rank wiring independently of firing. Two inhibitory edges also give a positive product.

| Example path into DNa02 | Edge signs | Summed product left / right |
|---|---|---:|
| AOTU016_b → PS049 | + / − | −215,004 / −202,752 |
| PS019 → PS059 | + / − | −166,940 / −174,512 |
| PFL3 → LAL126 | + / − | −94,440 / −113,328 |
| IN13B001 → AN04B003 | − / + | −113,115 / −80,584 |
| Proprioceptive SNppxx → AN04B003 | + / + | +16,985 / +33,635 |
| Tactile SNta29 → AN03A008 | + / + | +53,352 / +38,001 |

## VNC and body feedback

| Population | Model nodes |
|---|---:|
| All 27 superclasses | 166,701, including one mirrored brain cell |
| Ascending neurons | 1,846, plus 537 `sensory_ascending` and 2 provisional |
| VNC intrinsic | 13,161 |
| Sensory on the three main leg nerves | 3,915, including 645 labelled proprioceptive |
| Sensory on six nerves carrying leg afferents | 3,976, including 673 labelled proprioceptive |

The nerve count uses annotated entry nerves. The wider count includes DProN, VProN and ProAN. [Marin et al. 2024, Fig. 55A](https://doi.org/10.7554/eLife.97766.1).

The body drives 54 tarsal taste cells on sugar contact (43 LgLG4, 11 LgAG2). Joint angles are available in physics, and the sensory pipeline has no leg position, load or ground-touch encoder. [Receptor bindings](../../../src/fly_reembodiment/brain/malecns.py) · [Body stimulus wiring](../../../src/fly_reembodiment/foraging.py)

Leg feedback is a candidate for sustaining walking activity. These counts cannot establish normal rates for the upstream cells or what raises DNa02 in a walking fly. DNa02 firing starts rising about 250 ms before detected movement in tethered recordings. [Rayshubskiy et al. 2025, Fig. 6](https://pmc.ncbi.nlm.nih.gov/articles/PMC12279373/)

## Rerun from the repository root in PowerShell

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe scripts/dna02_input_audit_graph.py --top 5
.\.venv\Scripts\python.exe scripts/dna02_input_audit_rates.py
rg -n -i 'propriocep|leg_.*(sens|taste|sugar)|sweet_feet|joint_angles' src/
```

[Direct type inventory](dna02-input-audit/direct_types.tsv) · [Two-hop inventory](dna02-input-audit/two_hop_types.tsv) · [Superclass inventory](dna02-input-audit/superclasses.tsv) · [Leg nerves](dna02-input-audit/leg_nerves.tsv) · [Type firing](dna02-input-audit/direct_type_rates.tsv) · [Direct group firing](dna02-input-audit/direct_group_rates.tsv) · [Two-hop group firing](dna02-input-audit/two_hop_group_rates.tsv)
