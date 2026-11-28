#!/usr/bin/env python3
"""Write configs/circuits/senses_v783.json: eye, taste and feeding neuron IDs.

Selects real FlyWire v783 neurons from the pinned annotation table (hash checked):

* Compound-eye photoreceptors (cell types R1-6, R7, R8, including the dorsal rim)
  per eye, split into elevation bands by their annotated position along the
  dorsal-ventral axis (FlyWire ``pos_y`` grows ventrally: the ocelli sit near
  y = 23,000 and dorsal-rim R7/R8 near 50,000, other R7/R8 near 72,000).
  Azimuth is not mapped.
* Ocellar photoreceptors (sub class ``ocellar``).
* Taste neurons for sugar (sub classes ``sugar``, ``sugar/low_salt``) and water.
* The feeding motor neuron MN9 for the readout: Shiu et al. 2024 use root
  720575940660219265 (``figures.ipynb`` at commit 91bdd1e); in this annotation
  release it is type CB0701, and both CB0701 neurons are read out.

    uv run --frozen python scripts/build_senses_manifest.py
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path.home() / ".cache/fly-reembodiment/data"
ANNOTATIONS_SHA256 = "b214970b55d2fbe0853bba536fdcb9e28730f4eb7ab06f600491df795da683cd"
SHIU_MN9 = "720575940660219265"
EYE_TYPES = ("R1-6", "R7", "R8")


def build(annotations: Path, completeness: Path, bands: int) -> dict:
    digest = hashlib.sha256(annotations.read_bytes()).hexdigest()
    if digest != ANNOTATIONS_SHA256:
        raise ValueError(f"Annotation table hash mismatch: {digest}")
    ids = set(pd.read_csv(completeness, dtype=str).iloc[:, 0])
    table = pd.read_csv(annotations, sep="\t", dtype=str)
    table = table[table.root_id.isin(ids)].copy()
    table["pos_y"] = table.pos_y.astype(float)

    eyes = {}
    for side in ("left", "right"):
        eye = [[] for _ in range(bands)]
        for kind in EYE_TYPES:
            cells = table[(table.cell_type == kind) & (table.side == side)]
            # Equal-count bands within each type, dorsal (small y) first.
            order = cells.sort_values(["pos_y", "root_id"]).root_id.tolist()
            for band, chunk in enumerate(np.array_split(np.array(order, dtype=object), bands)):
                eye[band].extend(sorted(chunk.tolist()))
        eyes[side] = eye
    ocellar = sorted(table[table.cell_sub_class == "ocellar"].root_id)
    sugar = sorted(table[table.cell_sub_class.isin(["sugar", "sugar/low_salt"])].root_id)
    water = sorted(table[table.cell_sub_class == "water"].root_id)
    feeding = table[table.cell_type == "CB0701"]
    if SHIU_MN9 not in set(feeding.root_id):
        raise ValueError("Shiu's MN9 root is not a CB0701 neuron in this annotation release")
    return {
        "schema_version": 1,
        "name": "vision_taste_feeding_v783",
        "connectome_version": "783",
        "dataset_kind": "real_flywire_connectome",
        "annotation_source": {
            "repository": "https://github.com/flyconnectome/flywire_annotations",
            "commit": "a83b2776d60d5764cef36b927f5f9679c16c47a2",
            "file": "supplemental_files/Supplemental_file1_neuron_annotations.tsv",
            "sha256": ANNOTATIONS_SHA256,
        },
        "vision": {
            "eye_ids": eyes,
            "bands": bands,
            "band_order": "dorsal to ventral (FlyWire pos_y ascending, per side and cell type)",
            "cell_types": list(EYE_TYPES),
            "ocellar_ids": ocellar,
            "azimuth_mapped": False,
        },
        "taste": {"sugar_ids": sugar, "water_ids": water},
        "feeding_ids": sorted(feeding.root_id),
        "feeding_citation": (
            "Shiu et al. 2024, Nature 634:210, doi:10.1038/s41586-024-07763-9: sugar GRN "
            f"activation drives MN9 (root {SHIU_MN9}; figures.ipynb at commit 91bdd1e)"
        ),
        "limitations": [
            (
                "Real photoreceptors are graded, non-spiking cells; here each receives Poisson "
                "drive from the brightness of its eye's band (hand-made encoder)."
            ),
            (
                "Only eye and elevation band are mapped; position along the eye's front-back "
                "axis is not used."
            ),
            (
                "Taste neurons fire only while the fly is on food; the food is assumed to contain "
                "sugar and water (design assumption, not measured)."
            ),
            (
                "Leg and body touch, hearing, wind, gravity, temperature and humidity are not "
                "connected: the simulated world has none of these stimuli, or their sensory "
                "neurons lie in the nerve cord, outside this brain dataset."
            ),
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--annotations", type=Path, default=CACHE / "flywire_annotations.tsv")
    parser.add_argument(
        "--completeness",
        type=Path,
        default=CACHE / "flywire-v783/2025_Completeness_783.csv",
    )
    parser.add_argument("--bands", type=int, default=3)
    parser.add_argument("--output", type=Path, default=ROOT / "configs/circuits/senses_v783.json")
    args = parser.parse_args()
    manifest = build(args.annotations, args.completeness, args.bands)
    args.output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    counts = {
        "eyes": {s: [len(b) for b in e] for s, e in manifest["vision"]["eye_ids"].items()},
        "ocellar": len(manifest["vision"]["ocellar_ids"]),
        "sugar": len(manifest["taste"]["sugar_ids"]),
        "water": len(manifest["taste"]["water_ids"]),
        "feeding": manifest["feeding_ids"],
    }
    print(json.dumps(counts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
