"""Even out the left and right halves of the brain map (owner D-FLY-14 A, 2026-12-12).

One rule: every connection becomes the average of itself and its left/right mirror twin.

Twins: inside each cell type, left and right cells are paired one to one by how alike their wiring is
(same group and same eye column count too). A cell left over, because the other side has fewer cells of
its type or because the cell has no type, gets a twin added on the other side; the twin had no traced
connections, so after averaging both carry half. Cells with no side are their own twin. The total number
of synapses is unchanged. Off unless asked for: ``load_wiring("left_orns+even")``.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.optimize import linear_sum_assignment

TWIN_ID_OFFSET = 8_000_000_000_000  # added twins: this + the original cell's id
_OTHER = {"left": "right", "right": "left", "L": "R", "R": "L"}


def _unit_rows(m: sp.csr_matrix) -> sp.csr_matrix:
    norm = np.sqrt(np.asarray(m.multiply(m).sum(1)).ravel())
    return (sp.diags(1.0 / np.maximum(norm, 1e-12)) @ m).tocsr()


def pair_cells(table: pd.DataFrame, W: sp.csr_matrix, rounds: int = 4):
    """twin[i] = index of cell i's twin, i itself for unsided cells, -1 where the twin must be added."""
    n = len(table)
    side = table.side.to_numpy(dtype=object)
    left, right = side == "left", side == "right"
    names = table.type.fillna("").astype(str).to_numpy()
    codes, uniques = pd.factorize(names)
    nt = len(uniques)
    group = pd.to_numeric(table.group, errors="coerce").to_numpy(float)
    hexes = table[["assignedOlHex1", "assignedOlHex2"]].astype(float).to_numpy()
    A = abs(W).tocsr().astype(np.float32)
    both = {"in": A, "out": A.T.tocsr()}

    place = np.where(left, 0, np.where(right, 1, 2))
    typed = np.flatnonzero(names != "")

    def by_type(flip):  # partner totals per (type, side); flip swaps left and right partners
        p = np.where(place < 2, 1 - place, 2) if flip else place
        S = sp.csr_matrix((np.ones(len(typed), np.float32), (typed, codes[typed] + nt * p[typed])), shape=(n, 3 * nt))
        return _unit_rows(sp.hstack([m @ S for m in both.values()]).tocsr())

    plain, flipped = by_type(False), by_type(True)
    unit = _unit_rows(sp.hstack(list(both.values())).tocsr())
    order = [(np.flatnonzero(left & (codes == c)), np.flatnonzero(right & (codes == c)))
             for c in np.unique(codes[typed])]
    order = [(a, b) for a, b in order if len(a) and len(b)]
    base = []
    for a, b in order:
        s = (plain[a] @ flipped[b].T).toarray()
        same = group[a][:, None] == group[b][None, :]
        s = s + same
        if np.isfinite(hexes[a]).any() and np.isfinite(hexes[b]).any():
            d = np.abs(hexes[a][:, None] - hexes[b][None]).sum(2)
            s = s + np.where(np.isfinite(d), np.exp(-d / 2.0), 0.0)
        base.append(s)

    twin = np.full(n, -1, np.int64)
    twin[place == 2] = np.flatnonzero(place == 2)
    history = []
    for k in range(rounds + 1):
        if k:  # also compare cell by cell, through the pairs found so far
            ok = twin >= 0
            M = sp.csr_matrix((np.ones(ok.sum(), np.float32), (twin[ok], np.flatnonzero(ok))), shape=(n, n))
            through = (unit @ sp.block_diag([M, M]).T.tocsr()).tocsr()  # partner columns renamed to their twins
        new = twin.copy()
        new[place < 2] = -1
        for (a, b), s in zip(order, base, strict=True):
            if k:
                s = s + (unit[a] @ through[b].T).toarray()
            i, j = linear_sum_assignment(-s)
            new[a[i]], new[b[j]] = b[j], a[i]
        history.append(float((new != twin).mean()))
        twin = new
    return twin, history


def even_out(table: pd.DataFrame, W: sp.csr_matrix, rounds: int = 4):
    """Returns (table with added twins, evened W, twin index per cell, report)."""
    n = len(table)
    twin, history = pair_cells(table, W, rounds)
    alone = np.flatnonzero(twin < 0)
    added = table.iloc[alone].copy()
    for c in ("side", "somaSide", "rootSide"):
        added[c] = added[c].map(lambda x: _OTHER.get(x, x))
    added["statusLabel"] = [f"twin of {i} (owner D-FLY-14 A, 2026-12-12)" for i in added.index]
    added.index = pd.Index([str(TWIN_ID_OFFSET + int(i)) for i in added.index], name=table.index.name)
    big = pd.concat([table, added], verify_integrity=True)
    N = len(big)
    P = np.concatenate([twin, alone])
    P[alone] = np.arange(n, N)
    assert (P[P] == np.arange(N)).all()
    W = W.tocoo()
    w = sp.csr_matrix((W.data.astype(np.float64), (W.row, W.col)), shape=(N, N))
    m = sp.csr_matrix((W.data.astype(np.float64), (P[W.row], P[W.col])), shape=(N, N))
    E = ((w + m) * 0.5).tocsr()
    E.sum_duplicates()
    E.eliminate_zeros()
    E.sort_indices()
    total = float(abs(w).sum())
    report = {"cells": n, "twins_added": int(len(alone)), "pairs": int((twin[table.side.eq("left").to_numpy()] >= 0).sum()),
              "own_twin": int((P == np.arange(N)).sum()), "changed_per_round": history,
              "connections_before": int(w.nnz), "connections_after": int(E.nnz),
              "synapses_before": total, "synapses_after": float(abs(E).sum()),
              "synapses_shared_with_mirror": float(abs(w).minimum(abs(m)).sum() / total)}
    return big, E.astype(np.float32), P, report
