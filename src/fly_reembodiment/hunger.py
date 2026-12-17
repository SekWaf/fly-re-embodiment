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


# Taste: starvation raises sweet receptor-neuron release (Inagaki et al. 2012, Cell 148:583,
# PMC3295637). Starvation and dopamine (via DopEcR in Gr5a neurons) raise sucrose-evoked calcium
# in the sweet GRN terminals without changing their spike rate (Fig. S5). Release gain =
# starved/fed terminal response, as for smell above: Fig. 6E at 100 mM sucrose (the food used
# here), 1 day wet starvation, integrated dF/F fed ~27 -> starved ~123, read from the figure
# by eye (about +-1 on the ratio). At 400 mM the indicator saturates (~1.2x), so the 100 mM
# value is used. Only the 1-day point was measured, so shorter starvation is refused rather
# than interpolated. Applied to labellar LB3b/c (Gr5a labellar sugar neurons) and the leg
# sweet types LgLG4 (Gr64f) and LgAG2 (Gr61a) (Tastekin et al. 2025); that the leg neurons
# share the labellar gain is an assumption (UNVERIFIED).
SWEET_RELEASE_GAIN = 4.5
SWEET_MEASURED_HOURS = 24.0
SWEET_TYPES = ("LB3b", "LB3c", "LgLG4", "LgAG2")


def sweet_gain(hours: float) -> float:
    if not (math.isfinite(hours) and hours >= 0):
        raise ValueError("taste_hunger_hours must be finite and nonnegative")
    if hours == 0:
        return 1.0
    if hours < SWEET_MEASURED_HOURS:
        raise ValueError("sweet release gain is measured only after 1 day without food")
    return SWEET_RELEASE_GAIN


def apply_taste_hunger(brain, table, hours: float) -> float:
    """Scale every output synapse of the MaleCNS sweet receptor neurons; returns the gain."""
    import numpy as np

    gain = sweet_gain(hours)
    ids = [i for i in table.index[table.type.isin(SWEET_TYPES)].astype(str) if i in brain._index]
    if not ids:
        raise ValueError("no sweet receptor neurons in this brain")
    rows = np.flatnonzero(np.isin(brain._pre, np.array([brain._index[i] for i in ids])))
    if gain != 1.0:
        brain.scale_weight_rows(
            rows, np.full(len(rows), gain),
            label=f"hunger {hours:g} h: sweet receptor release x{gain:g} (Inagaki 2012 Fig 6E)",
        )
    return gain


def apply_smell_hunger_malecns(brain, table, hours: float) -> dict:
    """The measured smell gains above (sNPF on DM1/DM2/DM4, tachykinin on DM5) on every output
    synapse of the MaleCNS receptor neurons of each glomerulus; returns the gains."""
    import numpy as np

    applied = {}
    for glom, factor in gains(hours).items():
        ids = [i for i in table.index[table.cell_type.eq(f"ORN_{glom}")].astype(str) if i in brain._index]
        if not ids:
            raise ValueError(f"no ORN_{glom} receptor neurons in this brain")
        rows = np.flatnonzero(np.isin(brain._pre, np.array([brain._index[i] for i in ids])))
        if factor != 1.0:
            brain.scale_weight_rows(
                rows, np.full(len(rows), factor),
                label=f"hunger {hours:g} h: ORN_{glom} release x{factor:.2f} (Root 2011, Ko 2015)",
            )
        applied[glom] = round(factor, 3)
    return applied
