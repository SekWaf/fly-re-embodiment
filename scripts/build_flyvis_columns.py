#!/usr/bin/env python3
"""Assign FlyWire v783 optic-lobe neurons to FlyVis columns (cell type, eye, hex site u, v).

The local annotations hold no column labels (columns of Matsliah et al. 2024 are not in the
pinned table), so columns are derived, in two stages, per eye:

1. Anchors. L1, L2, L3 each get the synapse-weighted mean position (in the FlyVis hex plane) of
   the ommatidia of their R1-6 inputs (``configs/circuits/eye_map_v783.json``, itself a
   position-based approximation, see scripts/build_eye_map.py).
2. Propagation through connectivity. A cell type whose input synapses come mostly (>= 20 %) from
   already-placed types is placed at the synapse-weighted mean position of its placed inputs,
   round by round (L-cells -> Mi1/Tm1-4/C2/C3/... -> T4/T5 -> the rest).
Finally one affine map per eye, fitted so that L1 matches the lattice one-to-one (Hungarian
assignment), takes plane positions to the nearest FlyVis site of the cell's type. Every type
shares the same map, so columns agree across types.

Checks written to the output ("checks"): site coverage and crowding per type, and an
independent test: Mi1's own anatomical position in the medulla sheet (R7-style fit, no
connectivity) against its connectivity-derived column, with a random-pairing baseline.

    uv run --frozen python scripts/build_flyvis_columns.py
"""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).parent))
import build_eye_map as bem

from fly_reembodiment.vision_flyvis import (
    EXTENT,
    hex_distance,
    hex_site_xy,
    ommatidia_uv,
)

DATASET = bem.DATASET
ROOT = Path(__file__).resolve().parents[1]
FLYVIS_TYPES = [
    "C2",
    "C3",
    "L1",
    "L2",
    "L3",
    "L4",
    "L5",
    "Lawf1",
    "Lawf2",
    "Mi1",
    "Mi10",
    "Mi13",
    "Mi14",
    "Mi15",
    "Mi2",
    "Mi4",
    "Mi9",
    "T1",
    "T2",
    "T2a",
    "T3",
    "T4a",
    "T4b",
    "T4c",
    "T4d",
    "T5a",
    "T5b",
    "T5c",
    "T5d",
    "Tm1",
    "Tm16",
    "Tm2",
    "Tm20",
    "Tm3",
    "Tm4",
    "Tm5a",
    "Tm5b",
    "Tm5c",
    "Tm9",
    "TmY10",
    "TmY14",
    "TmY15",
    "TmY3",
    "TmY4",
    "TmY5a",
]
# FlyVis types with no FlyWire cell_type of that name in the pinned table (or a single cell):
SKIPPED = [
    "Am",
    "CT1(Lo1)",
    "CT1(M10)",
    "Mi11",
    "Mi12",
    "Mi3",
    "Tm28",
    "Tm30",
    "Tm5Y",
    "TmY13",
    "TmY18",
    "TmY9",
]
ANCHORS = ("L1", "L2", "L3")
MIN_COVERAGE = 0.20
EYES = ("left", "right")


def lattice_sites(partial: dict, ty: str) -> np.ndarray:
    if ty in partial:
        return np.array(partial[ty])
    return np.array(
        [
            (u, v)
            for u in range(-EXTENT, EXTENT + 1)
            for v in range(-EXTENT, EXTENT + 1)
            if abs(u + v) <= EXTENT
        ]
    )


def main() -> int:
    import flygym

    id_map = np.load(Path(flygym.__file__).parent.parent / bem.FLYGYM_IDMAP)
    omm_uv = ommatidia_uv(id_map)
    omm_xy = np.c_[hex_site_xy(omm_uv[:, 0], omm_uv[:, 1])]
    nodes = json.loads((ROOT / "configs/circuits/flyvis_nodes.json").read_text("utf-8"))
    partial = nodes["partial_sites"]
    eye_map = json.loads((ROOT / "configs/circuits/eye_map_v783.json").read_text("utf-8"))
    lamina = eye_map["lamina_to_ommatidia"]

    table = pd.read_csv(
        bem.ANNOTATIONS,
        sep="\t",
        usecols=["root_id", "cell_type", "side", "pos_x", "pos_y", "pos_z"],
        dtype={"root_id": str},
        low_memory=False,
    ).drop_duplicates("root_id")
    ids = pd.read_csv(bem.COMPLETENESS, dtype=str).iloc[:, 0].to_numpy()
    index_of = {v: i for i, v in enumerate(ids)}
    table = table[table.root_id.isin(index_of)].copy()
    table["idx"] = table.root_id.map(index_of)
    table = table[table.cell_type.isin(FLYVIS_TYPES) & table.side.isin(EYES)]
    print("neurons of FlyVis types:", len(table), flush=True)

    con = pd.read_parquet(
        DATASET / "2025_Connectivity_783.parquet",
        columns=["Presynaptic_Index", "Postsynaptic_Index", "Connectivity"],
    ).reset_index(drop=True)
    pre_all = con.Presynaptic_Index.to_numpy()
    post_all = con.Postsynaptic_Index.to_numpy()
    w_all = con.Connectivity.to_numpy().astype(float)
    n_total = len(ids)
    # total input synapses per neuron (to judge how much of a type's input is placed)
    in_total = np.bincount(post_all, weights=w_all, minlength=n_total)
    sel = np.isin(post_all, table.idx.to_numpy()) & np.isin(pre_all, table.idx.to_numpy())
    pre, post, w = pre_all[sel], post_all[sel], w_all[sel]
    del con, pre_all, post_all, w_all

    cells = {}
    checks = {"skipped_flyvis_types": SKIPPED, "eyes": {}}
    for eye_no, eye in enumerate(EYES):
        t = table[table.side == eye]
        pos = np.full((n_total, 2), np.nan)
        placed = {}  # type -> idx array
        for ty in ANCHORS:
            for rid, idx in zip(
                t.root_id[t.cell_type == ty], t.idx[t.cell_type == ty], strict=True
            ):
                entry = lamina.get(rid)
                if entry is None or entry[0] != eye:
                    continue
                oms = np.array([o for o, _ in entry[1]])
                wt = np.array([c for _, c in entry[1]], float)
                pos[idx] = (omm_xy[oms] * wt[:, None]).sum(0) / wt.sum()
            placed[ty] = t.idx[(t.cell_type == ty) & ~np.isnan(pos[t.idx.to_numpy(), 0])].to_numpy()
        # propagation rounds
        in_eye = np.zeros(n_total, bool)
        in_eye[t.idx.to_numpy()] = True
        remaining = [ty for ty in FLYVIS_TYPES if ty not in ANCHORS]
        order = list(ANCHORS)
        while remaining:
            is_placed = ~np.isnan(pos[:, 0])
            edge_ok = is_placed[pre] & in_eye[post]
            cover = {}
            for ty in remaining:
                members = t.idx[t.cell_type == ty].to_numpy()
                total = in_total[members].sum()
                got = w[edge_ok & np.isin(post, members)].sum()
                cover[ty] = got / total if total else 0.0
            ready = [ty for ty in remaining if cover[ty] >= MIN_COVERAGE]
            if not ready:
                checks["eyes"].setdefault(eye, {})["unplaced_types"] = {
                    ty: round(cover[ty], 3) for ty in remaining
                }
                break
            for ty in ready:
                members = t.idx[t.cell_type == ty].to_numpy()
                m = np.isin(post, members) & is_placed[pre]
                num = np.zeros((n_total, 2))
                den = np.zeros(n_total)
                np.add.at(num, post[m], pos[pre[m]] * w[m][:, None])
                np.add.at(den, post[m], w[m])
                ok = members[den[members] > 0]
                pos[ok] = num[ok] / den[ok][:, None]
                placed[ty] = ok
                remaining.remove(ty)
                order.append(ty)
        # fill-in: cells with no placed input take the mean position of all placed neighbours
        # (inputs and outputs among FlyVis-type cells of this eye), a few rounds
        for _ in range(6):
            is_placed = ~np.isnan(pos[:, 0])
            todo = in_eye & ~is_placed
            if not todo.any():
                break
            num = np.zeros((n_total, 2))
            den = np.zeros(n_total)
            for a, b in ((pre, post), (post, pre)):
                m = in_eye[a] & in_eye[b] & is_placed[b] & todo[a]
                np.add.at(num, a[m], pos[b[m]] * w[m][:, None])
                np.add.at(den, a[m], w[m])
            ok = np.flatnonzero(den > 0)
            if not len(ok):
                break
            pos[ok] = num[ok] / den[ok][:, None]
        for ty in order:
            members = t.idx[t.cell_type == ty].to_numpy()
            placed[ty] = members[~np.isnan(pos[members, 0])]
        # the global affine map, from L1 matched one-to-one to lattice sites
        l1 = placed["L1"]
        z = pos[l1]
        zs = (z - z.mean(0)) / z.std(0)
        ss = (omm_xy - omm_xy.mean(0)) / omm_xy.std(0)
        cost = ((zs[:, None, :] - ss[None, :, :]) ** 2).sum(-1)
        r, c = linear_sum_assignment(cost)
        design = np.c_[z[r], np.ones(len(r))]
        coef, *_ = np.linalg.lstsq(design, omm_xy[c], rcond=None)
        for _ in range(2):  # re-match under the fitted map, refit
            mapped = np.c_[z, np.ones(len(z))] @ coef
            cost = ((mapped[:, None, :] - omm_xy[None, :, :]) ** 2).sum(-1)
            r, c = linear_sum_assignment(cost)
            design = np.c_[z[r], np.ones(len(r))]
            coef, *_ = np.linalg.lstsq(design, omm_xy[c], rcond=None)
        eye_checks = checks["eyes"].setdefault(eye, {})
        eye_checks["order"] = order
        eye_checks["affine"] = coef.round(3).tolist()
        eye_checks["types"] = {}
        for ty in order:
            idx = placed[ty]
            sites = lattice_sites(partial, ty)
            site_xy = np.c_[hex_site_xy(sites[:, 0], sites[:, 1])]
            mapped = np.c_[pos[idx], np.ones(len(idx))] @ coef
            # averaging over several inputs contracts a type's cloud; restore the lattice spread
            mapped = (mapped - mapped.mean(0)) / mapped.std(0) * site_xy.std(0) + site_xy.mean(0)
            _, nearest = cKDTree(site_xy).query(mapped)
            uv = sites[nearest]
            roots = ids[idx]
            entry = cells.setdefault(ty, {"ids": [], "eye": [], "u": [], "v": []})
            entry["ids"] += roots.tolist()
            entry["eye"] += [eye_no] * len(idx)
            entry["u"] += uv[:, 0].tolist()
            entry["v"] += uv[:, 1].tolist()
            per_site = np.bincount(nearest, minlength=len(sites))
            eye_checks["types"][ty] = {
                "neurons": len(t[t.cell_type == ty]),
                "placed": len(idx),
                "sites_covered": f"{int((per_site > 0).sum())}/{len(sites)}",
                "max_per_site": int(per_site.max()),
            }
        # independent check: Mi1's own medulla position, fitted like the R7 map
        mi1 = t[t.cell_type == "Mi1"]
        mi1 = mi1[mi1.idx.isin(placed["Mi1"])]
        xyz = mi1[["pos_x", "pos_y", "pos_z"]].to_numpy() * bem.VOXEL_UM
        med = bem.standardize(bem.sheet_coords(xyz, front_is_posterior=True))
        omm = bem.standardize(bem.ommatidium_coords(id_map, eye))
        cost = ((med[:, None, :] - omm[None, :, :]) ** 2).sum(-1)
        rr, cc = linear_sum_assignment(cost)
        own = np.full(len(mi1), -1)
        own[rr] = cc
        got_u = np.array(cells["Mi1"]["u"])[-len(placed["Mi1"]) :]
        got_v = np.array(cells["Mi1"]["v"])[-len(placed["Mi1"]) :]
        order_idx = {int(i): k for k, i in enumerate(placed["Mi1"])}
        take = np.array([order_idx[int(i)] for i in mi1.idx])
        keep = own >= 0
        d = hex_distance(
            omm_uv[own[keep], 0], omm_uv[own[keep], 1], got_u[take][keep], got_v[take][keep]
        )
        rng = np.random.default_rng(0)
        shuf = rng.permutation(np.flatnonzero(keep))
        d0 = hex_distance(
            omm_uv[own[keep], 0], omm_uv[own[keep], 1], got_u[take][shuf], got_v[take][shuf]
        )
        eye_checks["mi1_position_vs_connectivity_columns"] = {
            "n": int(keep.sum()),
            "hex_distance_median": float(np.median(d)),
            "share_within_2": float((d <= 2).mean()),
            "random_pairing_median": float(np.median(d0)),
            "random_pairing_share_within_2": float((d0 <= 2).mean()),
        }
        print(eye, json.dumps(eye_checks["mi1_position_vs_connectivity_columns"]), flush=True)

    out = {
        "description": "FlyWire v783 neuron -> FlyVis cell type, eye (0 left, 1 right), hex site (u, v).",
        "method": __doc__,
        "annotation_sha256": hashlib.sha256(bem.ANNOTATIONS.read_bytes()).hexdigest(),
        "eye_map_sha256": hashlib.sha256(
            (ROOT / "configs/circuits/eye_map_v783.json").read_bytes()
        ).hexdigest(),
        "checks": checks,
        "cells": cells,
    }
    path = ROOT / "configs/circuits/flyvis_columns_v783.json"
    path.write_text(json.dumps(out, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    summary = {ty: sum(1 for _ in c["ids"]) for ty, c in cells.items()}
    print(json.dumps(checks["eyes"]["left"]["types"], indent=0)[:3000])
    print("types", len(summary), "neurons", sum(summary.values()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
