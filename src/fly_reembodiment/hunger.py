"""Hunger as the real fly does it: starvation changes how much the smell receptor neurons
release onto the antennal lobe, glomerulus by glomerulus (docs/tracks/hunger-numbers.md).

- sNPF route (Root et al. 2011, Cell): starvation raises sNPF receptor in the receptor neurons'
  axon terminals, so DM1, DM2 and DM4 terminals respond more. Release gain = starved/fed
  terminal response at the lowest vinegar dose (Root Fig 4C, read from the figure by eye:
  DM1 1.76, DM2 1.6, DM4 2.2; about +-0.2). At high doses the projection neurons saturate,
  which shrinks the effect there as in the data (Root Fig 1C; Ko et al. 2015 Fig 2C).
- Tachykinin route (Ko et al. 2015, eLife): starvation suppresses DM5 (Or85a) receptor output
  at high vinegar; starved/fed projection-neuron response 0.38 at 80% SV (Fig 2C).
- Not modelled: the low-dose-only decreases of VM2 and VA3 (Root Fig 1C), which a constant
  release factor cannot represent; mushroom-body changes (Tsao et al. 2018).
- Time course: gain(h) = 1 + (G - 1)(1 - exp(-h / 1.2 h)), a fit to Root Fig 2D (DM1; plateau
  by about 4 h). Calcium-to-release mapping is UNVERIFIED (dF/F is a saturating calcium signal).

Config: ``hunger_hours = <hours without food>`` (absent = not modelled, the earlier default).
"""

from __future__ import annotations

import math
from pathlib import Path

RELEASE_GAIN = {"DM1": 1.76, "DM2": 1.6, "DM4": 2.2, "DM5": 0.38}
TAU_H = 1.2


def gains(hours: float) -> dict:
    if not (math.isfinite(hours) and hours >= 0):
        raise ValueError("hunger_hours must be finite and nonnegative")
    k = 1 - math.exp(-hours / TAU_H)
    return {g: 1 + (gain - 1) * k for g, gain in RELEASE_GAIN.items()}


def apply_hunger(brain, dataset: Path, hours: float) -> dict:
    """Scale every output synapse of each glomerulus's receptor neurons; returns the gains."""
    from .brain import antennal_lobe as al

    table = al.load_annotations(dataset)
    ct = table.cell_type.fillna("")
    rows = al.load_rows(dataset)
    rows = rows.assign(pre=rows.pre.astype(str), post=rows.post.astype(str))
    simulated = set(brain.neuron_ids)
    applied = {}
    for glom, factor in gains(hours).items():
        orns = set(table.index[ct == f"ORN_{glom}"]) & simulated
        sel = rows[rows.pre.isin(orns) & rows.post.isin(simulated)]
        pairs = list(zip(sel.pre, sel.post, strict=True))
        if pairs and factor != 1.0:
            brain.scale_connections(
                pairs, factor, label=f"hunger {hours:g} h: ORN_{glom} release x{factor:.2f}"
            )
        applied[glom] = round(factor, 3)
    return applied
