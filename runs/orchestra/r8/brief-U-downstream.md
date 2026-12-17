# Helper U (Astra 6.2 high, web search, read-only): measured downstream firing for a fly rate-model fit

Context: we fit per-cell-type gain and bias of a connectome rate model (male Drosophila CNS, neuPrint MaleCNS
type names) to published recordings. v1 used only antennal-lobe targets (Olsen 2010 PN transfer, Gaudry PN
ipsi/contra ratio, PN/LN resting rates). Result: 94% of central cells rest below 0.5 Hz and an odor on one
antenna changes DNa02 by only ~0.1 Hz (real: about +12 Hz). The signal dies after the antennal lobe because
nothing downstream is constrained.

HELD OUT (do NOT report as a fit target; we test against it): Rayshubskiy et al. 2025 eLife 102230 fictive-odor
DNa02/DNa01 side responses (Fig. 5, 6C-D).

Find PUBLISHED, MEASURED numbers (spikes/s preferred; say clearly when only calcium imaging exists) for:
1. Lateral horn neurons: resting rate and odor-evoked rate change, per identified type where possible
   (Frechter 2019 eLife 44590; Jeanne 2018 Neuron; Jeanne & Wilson 2015 DA1 PN->LHN transfer function; Dolan 2019).
   Give the cell-type names exactly as the paper and, if stated, the hemibrain/FlyWire type names.
2. Kenyon cells: resting rate and odor response (Turner 2008; Murthy 2008), fraction responding.
3. MBONs: resting and odor-evoked rates per type (Hige 2015 Neuron; others).
4. Any neuron between the lateral horn / mushroom body and DNa02 with measured odor or steering-related firing:
   e.g. LAL neurons, PFL2/PFL3, DNae007, SIP022, CB0356, DNa01 or DNa02 resting rates from papers OTHER than
   Rayshubskiy 2025 (e.g. Chen 2018? Yang 2023? Rayshubskiy 2020 bioRxiv counts as the same study: flag it).
5. Any broad survey of spontaneous firing rates across Drosophila central-brain neurons (population statistics).

For every number: value, spread, n, preparation (sex, restrained/tethered, method), stimulus, exact source (figure
or table, URL). Mark anything you could not verify as UNVERIFIED. Be concise: a table per item, under 120 lines.
