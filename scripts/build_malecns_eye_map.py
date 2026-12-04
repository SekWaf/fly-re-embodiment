"""Register annotated MaleCNS lamina columns to the simulated compound eyes."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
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


def map_l3(table, dataset):
    """Infer missing L3 columns from majority synapse count to annotated same-eye Tm9."""
    l3 = table.loc[table.type.eq("L3"), ["side", *HEX]]
    tm9 = table.loc[table.type.eq("Tm9"), ["side", *HEX]].dropna(subset=HEX)
    l3_ids, tm9_ids = l3.index.astype(np.int64), tm9.index.astype(np.int64)
    matches = []
    path = malecns.checked_file(dataset, malecns.CONNECTIONS)
    with pa.memory_map(str(path), "r") as handle:
        reader = pa.ipc.open_file(handle)
        for i in range(reader.num_record_batches):
            batch = reader.get_batch(i)
            pre, post, count = (batch.column(k).to_numpy() for k in ("body_pre", "body_post", "weight"))
            relevant = np.isin(pre, l3_ids) & np.isin(post, tm9_ids)
            matches.append(np.column_stack((pre[relevant], post[relevant], count[relevant])))
    contacts = pd.DataFrame(np.concatenate(matches), columns=["l3", "tm9", "contacts"])
    contacts[["l3", "tm9"]] = contacts[["l3", "tm9"]].astype(str)
    contacts = contacts.join(l3.side, on="l3").join(tm9, on="tm9", rsuffix="_tm9")
    contacts = contacts.loc[contacts.side.eq(contacts.side_tm9)]
    votes = contacts.groupby(["l3", *HEX], as_index=False).contacts.sum()
    winners = votes.sort_values("contacts", ascending=False).drop_duplicates("l3").set_index("l3")
    totals = votes.groupby("l3").contacts.sum().reindex(winners.index)
    majority = winners.contacts > totals / 2
    predicted = winners.loc[majority, HEX]

    known = l3.dropna(subset=HEX)
    paired = predicted.join(known[HEX], how="inner", rsuffix="_known")
    exact = (paired[HEX].to_numpy() == paired[[f"{name}_known" for name in HEX]].to_numpy()).all(1)
    inferred = predicted.loc[~predicted.index.isin(known.index)].join(l3.side)
    checks = {
        "connection_sha256": malecns.FILES[malecns.CONNECTIONS],
        "method": "majority of same-eye L3-to-Tm9 synapses with assigned Tm9 hex",
        "annotated_columns_checked": len(paired),
        "exact_matches": int(exact.sum()),
        "inferred_ids": sorted(inferred.index),
    }
    return pd.concat([known, inferred]), checks


def build(table, id_map, *, dataset=None):
    cells = table.loc[table.type.isin(LAMINA)].dropna(subset=HEX)
    if not cells.side.isin(("left", "right")).all():
        raise ValueError("An assigned lamina cell is missing its eye side")
    mapping, checks = {}, {}
    l3, l3_checks = map_l3(table, dataset) if dataset is not None else (None, None)
    for side in ("left", "right"):
        eye = cells.loc[cells.side.eq(side)]
        slopes = {kind: direction_check(eye.loc[eye.type.eq(kind)]) for kind in LAMINA}
        columns = eye[HEX].drop_duplicates()
        column_coords = grid_coords(columns)
        coordinates = standardize(column_coords)
        ommatidia = standardize(ommatidium_coords(id_map, side))
        tree = cKDTree(ommatidia)
        distance, closest = tree.query(coordinates)
        assigned = dict(zip(map(tuple, columns.to_numpy()), closest.tolist(), strict=True))
        for body, column in zip(eye.index, eye[HEX].to_numpy(), strict=True):
            mapping[str(body)] = [side, [[assigned[tuple(column)], 1]]]
        spacing = np.median(tree.query(ommatidia, k=2)[0][:, 1])
        checks[side] = {
            "annotated_cells": eye.type.value_counts().sort_index().to_dict(),
            "annotated_columns": len(columns),
            "simulated_ommatidia": len(ommatidia),
            "simulated_ommatidia_used": len(set(closest)),
            "median_assignment_distance_in_ommatidial_spacings": float(np.median(distance) / spacing),
            "dorsal_y_and_anterior_z_soma_slopes": slopes,
        }
        if l3 is not None:
            eye_l3 = l3.loc[l3.side.eq(side)]
            locations = (grid_coords(eye_l3) - column_coords.mean(0)) / column_coords.std(0)
            _, facets = tree.query(locations)
            for body, facet in zip(eye_l3.index, facets.tolist(), strict=True):
                mapping[str(body)] = [side, [[facet, 1]]]
            checks[side]["mapped_l3_cells"] = len(eye_l3)
    result = {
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
    if l3_checks is not None:
        result["l3_mapping"] = l3_checks
        result["method"] += ", with missing L3 positions inferred through Tm9"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--include-l3", action="store_true", help="Include native and inferred L3 columns")
    args = parser.parse_args()

    import flygym

    id_map = np.load(Path(flygym.__file__).parent.parent / FLYGYM_IDMAP)
    output = build(
        malecns.annotations(args.dataset), id_map, dataset=args.dataset if args.include_l3 else None,
    )
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output["checks"], indent=2))


if __name__ == "__main__":
    main()
