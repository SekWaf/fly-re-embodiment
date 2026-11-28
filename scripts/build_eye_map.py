#!/usr/bin/env python3
"""Map every FlyWire v783 compound-eye photoreceptor to one of FlyGym's 721 ommatidia per eye.

FlyWire gives each photoreceptor one position point (annotation table, 4 x 4 x 40 nm voxels).
R7 and R8 points lie in the medulla, one R7/R8 pair per column (about 1.5 um apart, columns
about 6 um apart); R1-6 points lie in the lamina. Both sheets keep the eye's layout
(retinotopy), so a photoreceptor's place in its sheet says which part of the visual field it
sees. Orientation:

* dorsal-ventral: FlyWire y grows ventrally (checked: protocerebral-bridge EPG neurons have
  smaller y than antennal-lobe receptors), in lamina and medulla alike;
* front-back: FlyWire z grows posteriorly (antennal lobe z ~ 660, protocerebral bridge ~ 4,100
  sections). In the lamina the eye's front is the lamina's front; in the medulla it is reversed
  by the outer optic chiasm: Zhao et al. 2025 (Nature 646:135, Results) "the +h axis points
  towards the posterior medulla, corresponding to anterior on the eye because of the optic
  chiasm".

FlyGym's ommatidia: image row grows ventrally; the front of the left eye is at high image
columns and of the right eye at low columns (checked by rendering food marks around the fly,
scratchpad eye_orientation_probe.py, 2026-11-26).

Each sheet is flattened to (elevation, front-back) by projecting onto its two main axes,
then both point clouds are standardized per axis and matched: R7 one-to-one to ommatidia
(Hungarian), each R8 to its paired R7's ommatidium, each R1-6 to the nearest ommatidium.
This is an approximation of the real column-to-ommatidium map (no published map is used).

Lamina monopolar cells L1, L2 and L3 (the real targets of R1-6 histamine) get the ommatidia
of their presynaptic R1-6 with synapse counts, from the connectome itself
(``lamina_to_ommatidia``), for the sign-corrected eye encoder in senses.py.

    uv run --frozen python scripts/build_eye_map.py
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree

ANNOTATIONS = Path.home() / ".cache/fly-reembodiment/data/flywire_annotations.tsv"
DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
COMPLETENESS = DATASET / "2025_Completeness_783.csv"
LAMINA_TYPES = ("L1", "L2", "L3")
VOXEL_UM = np.array([0.004, 0.004, 0.04])
SIDE_AXES: list = []  # front-back axis per sheet, for the report
FLYGYM_IDMAP = "flygym/assets/model/neuromechfly/vision/ommatidia_id_map.npy"


def ommatidium_coords(id_map: np.ndarray, eye: str) -> np.ndarray:
    """(elevation up, front positive) per ommatidium, image units."""
    count = int(id_map.max())
    rows, cols = np.nonzero(id_map)
    ids = id_map[id_map > 0] - 1
    n = np.bincount(ids, minlength=count)
    row = np.bincount(ids, weights=rows, minlength=count) / n
    col = np.bincount(ids, weights=cols, minlength=count) / n
    front = col if eye == "left" else -col
    return np.c_[-row, front]


def sheet_coords(xyz_um: np.ndarray, front_is_posterior: bool) -> np.ndarray:
    """(elevation up, front positive) on the sheet's plane: the in-plane axis closest to
    dorsal-ventral, and the in-plane axis orthogonal to it, signed by the z rule."""
    c = xyz_um - xyz_um.mean(0)
    _, _, vt = np.linalg.svd(c, full_matrices=False)
    plane = vt[:2]
    up = plane.T @ (plane @ np.array([0.0, -1.0, 0.0]))  # dorsal = -y, projected in-plane
    up /= np.linalg.norm(up)
    normal = np.cross(plane[0], plane[1])
    side = np.cross(normal, up)
    side /= np.linalg.norm(side)
    if (side[2] > 0) != front_is_posterior:
        side = -side
    SIDE_AXES.append([round(float(v), 3) for v in side])
    return np.c_[c @ up, c @ side]


def standardize(p: np.ndarray) -> np.ndarray:
    return (p - p.mean(0)) / p.std(0)


def build(annotations: Path, completeness: Path, id_map: np.ndarray) -> tuple[dict, dict]:
    table = pd.read_csv(
        annotations,
        sep="\t",
        usecols=["root_id", "pos_x", "pos_y", "pos_z", "cell_type", "side"],
        dtype={"root_id": str},
        low_memory=False,
    )
    # Only neurons in the simulated brain (536 annotated photoreceptors are not in it).
    table = table[table.root_id.isin(set(pd.read_csv(completeness, dtype=str).iloc[:, 0]))]
    mapping, checks = {}, {}
    for eye in ("left", "right"):
        omm = standardize(ommatidium_coords(id_map, eye))
        tree = cKDTree(omm)
        cells = {}
        for t in ("R7", "R8", "R1-6"):
            g = table[(table.cell_type == t) & (table.side == eye)]
            cells[t] = (g.root_id.tolist(), g[["pos_x", "pos_y", "pos_z"]].to_numpy() * VOXEL_UM)
        med_xyz = np.vstack([cells["R7"][1], cells["R8"][1]])
        med = standardize(sheet_coords(med_xyz, front_is_posterior=True))
        n7 = len(cells["R7"][0])
        r7 = med[:n7]
        cost = ((r7[:, None, :] - omm[None, :, :]) ** 2).sum(-1)
        rows, cols = linear_sum_assignment(cost)
        r7_omm = np.empty(n7, dtype=int)
        r7_omm[rows] = cols
        pair_d, pair = cKDTree(cells["R7"][1]).query(cells["R8"][1])
        r8_omm = r7_omm[pair]
        lam = standardize(sheet_coords(cells["R1-6"][1], front_is_posterior=False))
        _, r16_omm = tree.query(lam)
        for ids, omms in (
            (cells["R7"][0], r7_omm),
            (cells["R8"][0], r8_omm),
            (cells["R1-6"][0], r16_omm),
        ):
            for root, o in zip(ids, omms, strict=True):
                mapping[root] = [eye, int(o)]
        # Smoothness: neighbouring R7 columns should land on neighbouring ommatidia.
        _, nb = cKDTree(cells["R7"][1]).query(cells["R7"][1], k=7)
        spacing = np.median(tree.query(omm, k=2)[0][:, 1])
        jump = np.linalg.norm(omm[r7_omm[nb[:, 1:]]] - omm[r7_omm][:, None, :], axis=2) / spacing
        checks[eye] = {
            "R7": n7,
            "R8": len(cells["R8"][0]),
            "R1-6": len(cells["R1-6"][0]),
            "ommatidia": len(omm),
            "ommatidia_with_R7": len(set(r7_omm.tolist())),
            "ommatidia_with_any_photoreceptor": len(set(r7_omm.tolist()) | set(r16_omm.tolist())),
            "R8_to_R7_partner_um_median": float(np.median(pair_d)),
            "R7_neighbour_jump_ommatidia_median": float(np.median(jump)),
            "R7_neighbour_jump_ommatidia_p90": float(np.percentile(jump, 90)),
            "R1-6_per_ommatidium_median": float(
                np.median(np.bincount(r16_omm, minlength=len(omm)))
            ),
            "front_back_axis_xyz_medulla_lamina": SIDE_AXES[-2:],
        }
    return mapping, checks


def lamina_map(mapping: dict, annotations: Path, completeness: Path) -> dict:
    """L1-L3 id -> [eye, [[ommatidium, R1-6 synapses], ...]] from R1-6 -> L synapses."""
    import pyarrow.dataset as ds

    ids = pd.read_csv(completeness, dtype=str).iloc[:, 0].to_numpy()
    index_of = {v: i for i, v in enumerate(ids)}
    table = pd.read_csv(
        annotations, sep="	", usecols=["root_id", "cell_type"], dtype=str
    ).drop_duplicates("root_id")
    r16 = [i for i in table.root_id[table.cell_type == "R1-6"] if i in mapping]
    lam = {i for i in table.root_id[table.cell_type.isin(LAMINA_TYPES)] if i in index_of}
    rows = (
        ds.dataset(completeness.parent / "2025_Connectivity_783.parquet")
        .to_table(
            columns=["Presynaptic_Index", "Postsynaptic_Index", "Connectivity"],
            filter=ds.field("Presynaptic_Index").isin([index_of[i] for i in r16]),
        )
        .to_pandas()
    )
    rows["post"] = ids[rows.Postsynaptic_Index.to_numpy()]
    rows = rows[rows.post.isin(lam)]
    rows["pre"] = ids[rows.Presynaptic_Index.to_numpy()]
    out = {}
    for post, g in rows.groupby("post"):
        eyes = [mapping[p][0] for p in g.pre]
        eye = max(set(eyes), key=eyes.count)
        w: dict[int, int] = {}
        for p, c in zip(g.pre, g.Connectivity, strict=True):
            if mapping[p][0] == eye:
                o = int(mapping[p][1])
                w[o] = w.get(o, 0) + int(c)
        out[post] = [eye, sorted([o, c] for o, c in w.items())]
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--annotations", type=Path, default=ANNOTATIONS)
    parser.add_argument("--output", type=Path, default=Path("configs/circuits/eye_map_v783.json"))
    args = parser.parse_args()
    import flygym

    id_map = np.load(Path(flygym.__file__).parent.parent / FLYGYM_IDMAP)
    mapping, checks = build(args.annotations, COMPLETENESS, id_map)
    lamina = lamina_map(mapping, args.annotations, COMPLETENESS)
    for eye in ("left", "right"):
        cells = [v for v in lamina.values() if v[0] == eye]
        checks[eye]["L1-3_with_R1-6_input"] = len(cells)
        checks[eye]["L1-3_ommatidia_per_cell_median"] = float(np.median([len(v[1]) for v in cells]))
        checks[eye]["ommatidia_seen_by_L1-3"] = len({o for v in cells for o, _ in v[1]})
    out = {
        "description": __doc__.split("\n\n")[0],
        "method": "position-based approximation; see scripts/build_eye_map.py",
        "orientation_source": "Zhao et al. 2025 Nature 646:135 (medulla front-back reversed)",
        "annotation_sha256": hashlib.sha256(args.annotations.read_bytes()).hexdigest(),
        "checks": checks,
        "photoreceptor_to_ommatidium": mapping,
        "lamina_to_ommatidia": lamina,
    }
    args.output.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(checks, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
