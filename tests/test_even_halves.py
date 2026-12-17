import numpy as np
import pandas as pd
import scipy.sparse as sp

from fly_reembodiment.brain.even_halves import even_out


def _brain(seed=0):
    """Left/right copies of a random net in shuffled order, plus noise, one extra left cell, one untyped, one midline."""
    rng = np.random.default_rng(seed)
    k = 12
    kinds = [f"T{i // 3}" for i in range(k)]
    half = rng.poisson(6, (k, k)) * (rng.random((k, k)) < 0.5)
    cross = rng.poisson(6, (k, k)) * (rng.random((k, k)) < 0.3)
    perm = rng.permutation(k)
    W = np.zeros((2 * k + 3, 2 * k + 3))
    W[:k, :k], W[:k, k:2 * k] = half, cross[:, perm]
    W[k:2 * k, k:2 * k], W[k:2 * k, :k] = half[np.ix_(perm, perm)], cross[perm]
    W[2 * k, :5], W[2 * k + 1, :4], W[2 * k + 2, 3:9], W[2, 2 * k + 2] = 3, -2, 5, 7
    names = kinds + [kinds[i] for i in perm] + ["T0", None, "mid"]
    side = ["left"] * k + ["right"] * k + ["left", "right", None]
    t = pd.DataFrame({"type": names, "side": side}, index=[str(i + 10) for i in range(len(side))])
    for c in ("somaSide", "rootSide"):
        t[c] = t.side.map({"left": "L", "right": "R"})
    t["group"], t["assignedOlHex1"], t["assignedOlHex2"], t["statusLabel"] = np.nan, np.nan, np.nan, ""
    return t, sp.csr_matrix(W.astype(np.float32)), perm, k


def test_halves_are_exact_mirrors_and_synapses_are_kept():
    t, W, _, _ = _brain()
    big, E, P, rep = even_out(t, W)
    assert (E[P][:, P] != E).nnz == 0
    assert len(big) == len(t) + 2 == rep["cells"] + rep["twins_added"]
    assert np.isclose(E.sum(), W.sum())
    flip = {"left": "right", "right": "left"}
    for i, j in enumerate(P):
        a, b = big.iloc[i], big.iloc[j]
        assert (a.type == b.type) or (pd.isna(a.type) and pd.isna(b.type))
        assert b.side == flip.get(a.side, a.side) or (i == j and pd.isna(a.side))


def test_pairing_recovers_a_hidden_mirror_copy():
    t, W, perm, k = _brain(3)
    _, _, P, _ = even_out(t, W)
    truth = np.empty(k, int)
    truth[perm] = np.arange(k) + k
    assert (P[:k] == truth).mean() >= 0.9
