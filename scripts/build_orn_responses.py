#!/usr/bin/env python3
"""Build the measured receptor-response table for apple cider vinegar (ACV).

Source: DoOR 2.0 (Muench & Galizia 2016, Sci Rep 6:21841), the merged database of
published receptor-neuron recordings (Hallem & Carlson 2006 and about 40 others). Files are
downloaded once (free, public repository ropensci/DoOR.data) into
``~/.cache/fly-reembodiment/data/door``:

* ``door_response_matrix.csv``: merged response of every odour x receptor, rescaled 0..1 per
  receptor (0 = background firing, 1 = that receptor's strongest known odour);
* one ``<receptor>.csv`` per receptor with the raw per-study values, from which the receptor's
  strongest response in spikes/s is read (studies in spikes/s only: names ending EN, WT, RR);
* ``door_mappings.csv``: receptor -> glomerulus.

response_hz(receptor, odour) = merged value x that receptor's strongest raw response.
The 0..1 merge and this conversion are DoOR's rescaling, not a new measurement; the
conversion to Hz is approximate (UNVERIFIED against Hallem & Carlson's own table).

ACV is a mixture; Semmelhack & Wang 2009 treated it as a whole. Faucher et al. 2013
(PMC3574157, Fig 2D) tested components and found that ACV excites ab1A (Or42b, DM1), ab1B
(Or92a, VA2) and ab2A (Or59b, DM4) through ethyl acetate and acetoin, while acetic acid and
ethanol excited none of the antennal basiconic neurons they recorded. Acetic acid acts
through ionotropic receptors such as Ir64a (glomeruli DC4 and DP1m), which DoOR also holds,
so the table keeps three components: ethyl acetate, acetoin (3-hydroxy-2-butanone) and
acetic acid.

    uv run --frozen python scripts/build_orn_responses.py
"""

import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

DOOR = Path.home() / ".cache/fly-reembodiment/data/door"
BASE = "https://raw.githubusercontent.com/ropensci/DoOR.data/master/data/"
COMPONENTS = {
    "ethyl acetate": "XEKOWRVHYACXOJ-UHFFFAOYSA-N",
    "acetoin": "ROWKJAVDOGWPAT-UHFFFAOYSA-N",
    "acetic acid": "QTBSBXVTEAMEQO-UHFFFAOYSA-N",
}
OUT = Path("configs/circuits/orn_responses_acv_v783.json")
# Hand-set values where DoOR holds no number but the literature says the channel responds.
# The sizes are UNVERIFIED guesses; only "responds" is from a paper.
HAND_SET_HZ = {
    # Faucher et al. 2013: acetoin stimulates ab1B (Or92a, VA2); DoOR has no acetoin value.
    ("VA2", "acetoin"): 100.0,
    # Semmelhack & Wang 2009: ACV robustly activates DP1m (Ir64a acid channel); DoOR's Ir64a
    # entries are in other units, so no Hz.
    ("DP1m", "acetic acid"): 100.0,
}


def fetch(name: str) -> Path:
    DOOR.mkdir(parents=True, exist_ok=True)
    path = DOOR / name
    if not path.exists():
        path.write_bytes(urllib.request.urlopen(BASE + name, timeout=60).read())
    return path


def main() -> int:
    merged = pd.read_csv(fetch("door_response_matrix.csv"), sep=";", index_col=0)
    mapping = pd.read_csv(fetch("door_mappings.csv"), sep=";", index_col=0)
    table = {}
    for _, row in mapping.iterrows():
        glom, receptor = str(row["code"]), str(row["receptor"])
        if glom in ("nan", "?") or receptor not in merged.columns:
            continue
        raw = pd.read_csv(fetch(f"{receptor}.csv"), sep=";", index_col=0)
        hz_cols = [c for c in raw.columns if c.endswith((".EN", ".WT", ".RR"))]
        rmax = float(np.nanmax(raw[hz_cols].to_numpy(dtype=float))) if hz_cols else float("nan")
        entry = {"receptor": receptor, "rmax_hz": rmax, "components": {}}
        for name, key in COMPONENTS.items():
            value = merged.at[key, receptor] if key in merged.index else float("nan")
            entry["components"][name] = {
                "merged_0_1": None if np.isnan(value) else float(value),
                "response_hz": None if np.isnan(value) or np.isnan(rmax) else float(value * rmax),
            }
        table.setdefault(glom, []).append(entry)
    for (glom, comp), hz in HAND_SET_HZ.items():
        entry = table[glom][0]
        entry["components"][comp] = {"merged_0_1": None, "response_hz": hz, "hand_set": True}
    out = {
        "source": "DoOR 2.0 (Muench & Galizia 2016), merged receptor recordings",
        "components": COMPONENTS,
        "glomeruli": table,
    }
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(OUT, len(table), "glomeruli")
    for g in ("DM1", "VA2", "DM4", "DP1m", "DM2", "VM2", "DC4", "DM5"):
        for e in table.get(g, []):
            comps = {
                k: None if v["response_hz"] is None else round(v["response_hz"])
                for k, v in e["components"].items()
            }
            print(g, e["receptor"], e["rmax_hz"], comps)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
