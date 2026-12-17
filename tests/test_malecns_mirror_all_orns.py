"""Lean-trace diagnostic: one antenna replaced by a mirror of the other (off by default)."""

import numpy as np
import pytest
from test_malecns_mirror_left_orns import copy_id, graph  # noqa: F401

from fly_reembodiment.brain import malecns


@pytest.mark.parametrize("onto", ["left", "right"])
def test_one_antenna_copies_the_other_and_silences_its_own(graph, onto):  # noqa: F811
    table, pre, post, counts = graph
    extended, p, _, weights, report = malecns.mirror_all_orns(table, pre, post, counts, onto)
    source = {"left": "right", "right": "left"}[onto]
    orn = table.type.str.startswith("ORN_")
    originals = table.index[orn & table.side.eq(source)]
    silenced = table.index[orn & table.side.eq(onto)]
    copies = extended.iloc[len(table):]
    assert list(copies.index) == [copy_id(i) for i in originals]
    assert copies.side.eq(onto).all()
    assert extended.loc[silenced, "side"].eq("").all()
    assert report["copies"] == len(originals) and report["silenced"] == len(silenced)
    # every output of a silenced cell is zero; every other original edge is unchanged
    n = len(pre)
    own = np.isin(pre, table.index.get_indexer(silenced))
    assert np.all(weights[:n][own] == 0)
    assert np.array_equal(weights[:n][~own], counts[~own])
    # copies' outputs sum to the originals' outputs (split over counterparts)
    src = np.isin(pre, table.index.get_indexer(originals))
    new = p[n:] >= len(table)
    assert np.isclose(weights[n:][new].sum(), counts[src].sum())


def test_right_dm1_relay_edge_lands_on_left_relays(graph):  # noqa: F811
    table, pre, post, counts = graph
    extended, p, q, weights, _ = malecns.mirror_all_orns(table, pre, post, counts, "left")
    ids = extended.index
    edges = {(ids[a], ids[b]): w for a, b, w in zip(p[len(pre):], q[len(pre):], weights[len(pre):])}
    # 2 -> 40 (8 synapses, group 1 right) splits over left group-1 relays 41 and 42
    assert edges[(copy_id("2"), "41")] == 4 and edges[(copy_id("2"), "42")] == 4


def test_model_option_is_off_by_default_and_exclusive():
    import inspect

    sig = inspect.signature(malecns.model)
    assert sig.parameters["mirror_all_orns"].default is None
    with pytest.raises(ValueError):
        malecns.mirror_all_orns(None, None, None, None, "both")
