"""Register annotated MaleCNS lamina columns to the simulated compound eyes."""

import argparse
import json
from pathlib import Path

import numpy as np
from build_eye_map import FLYGYM_IDMAP, ommatidium_coords, standardize
from scipy.spatial import cKDTree

from fly_reembodiment.brain import malecns

HEX = ["assignedOlHex1", "assignedOlHex2"]
LAMINA = ("L1", "L2")


def grid_coords(table):
    """Dorsal and anterior coordinates in hex spacings, relative to the eye center."""
    q, p = (table[HEX].to_numpy(dtype=float) - [18, 19]).T
    return np.column_stack((np.sqrt(3) * (q + p) / 2, (q - p) / 2))


def direction_check(cells):
    """Check the grid against somata in the lamina, before the optic chiasm."""
    cells = cells.dropna(subset=["somaLocation"])
    uv = grid_coords(cells)
    xyz = np.stack(cells.somaLocation)
    if len(xyz) < 40:
        raise ValueError("Insufficient optic landmarks for the directional check")
    design = np.column_stack((np.ones(len(cells)), uv))
    _, dorsal, anterior = np.linalg.lstsq(design, xyz, rcond=None)[0]
    if dorsal[1] >= 0 or anterior[2] >= 0:
        raise ValueError("Lamina coordinates disagree with the expected dorsal/anterior directions")
    return [dorsal[1], anterior[2]]


def build(table, id_map):
    cells = table.loc[table.type.isin(LAMINA)].dropna(subset=HEX)
    if not cells.side.isin(("left", "right")).all():
        raise ValueError("An assigned lamina cell is missing its eye side")
    mapping, checks = {}, {}
    for side in ("left", "right"):
        eye = cells.loc[cells.side.eq(side)]
        slopes = {kind: direction_check(eye.loc[eye.type.eq(kind)]) for kind in LAMINA}
        columns = eye[HEX].drop_duplicates()
        coordinates = standardize(grid_coords(columns))
        ommatidia = standardize(ommatidium_coords(id_map, side))
        distance, closest = cKDTree(ommatidia).query(coordinates)
        assigned = dict(zip(map(tuple, columns.to_numpy()), closest.tolist(), strict=True))
        for body, column in zip(eye.index, eye[HEX].to_numpy(), strict=True):
            mapping[str(body)] = [side, [[assigned[tuple(column)], 1]]]
        spacing = np.median(cKDTree(ommatidia).query(ommatidia, k=2)[0][:, 1])
        checks[side] = {
            "annotated_cells": eye.type.value_counts().sort_index().to_dict(),
            "annotated_columns": len(columns),
            "simulated_ommatidia": len(ommatidia),
            "simulated_ommatidia_used": len(set(closest)),
            "median_assignment_distance_in_ommatidial_spacings": float(np.median(distance) / spacing),
            "dorsal_y_and_anterior_z_soma_slopes": slopes,
        }
    return {
        "annotation_sha256": malecns.FILES[malecns.ANNOTATIONS],
        "method": "published eye hexes matched to simulated facets by normalized position",
        "column_coordinate_reference": "https://doi.org/10.1038/s41586-025-08746-0",
        "checks": checks,
        "vision": {
            "bands": 3,
            "eye_ids": {"left": [[], [], []], "right": [[], [], []]},
            "ocellar_ids": [],
        },
        "lamina_to_ommatidia": mapping,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    import flygym

    id_map = np.load(Path(flygym.__file__).parent.parent / FLYGYM_IDMAP)
    output = build(malecns.annotations(args.dataset), id_map)
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output["checks"], indent=2))


if __name__ == "__main__":
    main()
