from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from fly_reembodiment.brain import malecns
from fly_reembodiment.orn import OrnSense
from fly_reembodiment.parts import RestingFiring
from fly_reembodiment.pipeline import StepContext


@pytest.fixture
def graph():
    rows = [
        ("1", "ORN_DM1", "L", None, None),
        ("10", "ORN_DM1", "R", None, None),
        ("2", "ORN_DM1", "R", None, None),
        ("11", "ORN_DM1", "R", None, None),
        ("12", "ORN_DM1", "unknown", None, None),
        ("20", "ORN_VA2", "R", None, None),
        ("30", "ORN_DM4", "L", None, None),
        ("40", "Relay", None, "R", 1),
        ("41", "Relay", None, "L", 1),
        ("42", "Relay", None, "L", 1),
        ("43", "Fallback", None, "R", 2),
        ("44", "Fallback", None, "L", 3),
        ("45", "Kept", None, "R", None),
        ("50", "Inhib", None, "R", None),
        ("60", "MID", None, None, None),
    ]
    table = pd.DataFrame(rows, columns=["bodyId", "type", "rootSide", "somaSide", "group"])
    table = table.set_index("bodyId")
    table["side"] = table.rootSide.map(malecns.SIDES).fillna(table.somaSide.map(malecns.SIDES))
    table["cell_type"] = table.type
    table["instance"] = table.type + "_" + table.rootSide.fillna("")
    table["statusLabel"] = "original"
    edges = [
        ("2", "40", 8), ("2", "20", 3), ("2", "2", 2), ("10", "40", 13),
        ("11", "43", 20), ("11", "45", 1), ("20", "11", 4),
        ("50", "2", -5), ("60", "11", -6),
    ]
    source, target, weights = zip(*edges, strict=True)
    pre = table.index.get_indexer(source).astype(np.int32)
    post = table.index.get_indexer(target).astype(np.int32)
    return table, pre, post, np.asarray(weights, dtype=float)


def copy_id(source):
    return str(malecns.MIRROR_ID_OFFSET + int(source))


def test_mirror_balances_types_and_splits_edges(graph):
    table, pre, post, counts = graph
    extended, p, q, weights, report = malecns.mirror_left_orns(*graph)
    new_dm1, new_dm1_second, new_va2 = map(copy_id, ("2", "11", "20"))
    assert list(extended.index[len(table):]) == [new_dm1, new_dm1_second, new_va2]
    assert extended.iloc[len(table):].side.eq("left").all()
    assert extended.iloc[len(table):].rootSide.eq("L").all()
    pd.testing.assert_frame_equal(extended.iloc[:len(table)], table)
    receptors = extended[extended.type.str.startswith("ORN_")]
    for kind, expected in {"ORN_DM1": (3, 3), "ORN_VA2": (1, 1), "ORN_DM4": (1, 0)}.items():
        sides = receptors.loc[receptors.type.eq(kind), "side"]
        assert (int(sides.eq("left").sum()), int(sides.eq("right").sum())) == expected
    for before, after in ((pre, p), (post, q), (counts, weights)):
        assert after[:len(before)].tobytes() == before.tobytes()
    actual = {
        (extended.index[src], extended.index[dst]): weight
        for src, dst, weight in zip(p[len(pre):], q[len(pre):], weights[len(pre):], strict=True)
    }
    assert actual == {
        (new_dm1, "41"): 4, (new_dm1, "42"): 4, (new_dm1, new_va2): 3,
        (new_dm1, new_dm1): 2, (new_dm1_second, "44"): 20, (new_dm1_second, "45"): 1,
        (new_va2, new_dm1_second): 4, ("50", new_dm1): -5, ("60", new_dm1_second): -6,
    }
    assert report["copies"] == 3
    assert report["synapses_added"] == sum(abs(weight) for weight in actual.values()) == 49
    assert report["synapses_partner_kept_same_side"] == 6
    assert report["types"]["ORN_DM1"] == {
        "nL_before": 1, "nL_after": 3, "nR": 3,
        "synapses_added": 45, "synapses_partner_kept_same_side": 6,
    }
    assert report["types"]["ORN_VA2"]["synapses_added"] == 4


def test_default_and_explicit_off_leave_graph_and_annotations_identical(graph, tmp_path, monkeypatch):
    table, pre, post, counts = graph
    original = table.copy(deep=True)
    endpoints = {"body_pre": table.index[pre].astype(int), "body_post": table.index[post].astype(int)}
    pd.DataFrame(endpoints | {"weight": abs(counts)}).to_feather(tmp_path / malecns.CONNECTIONS)
    pd.DataFrame({
        "body": table.index.astype(int),
        "consensus_nt": ["gaba" if cell in ("50", "60") else "acetylcholine"
                         for cell in table.index],
    }).to_feather(tmp_path / malecns.TRANSMITTERS)
    monkeypatch.setattr(malecns, "checked_file", lambda dataset, name: dataset / name)
    monkeypatch.setattr("fly_reembodiment.slots.acquire_brain_slot", lambda _: None)

    def capture(_, ids, __, p, q, signed, provenance, *, seed):
        return SimpleNamespace(ids=ids, pre=p, post=q, counts=signed, provenance=provenance)

    monkeypatch.setattr(malecns.FastBrain, "from_signed_counts", capture)
    default = malecns.model(tmp_path, table, [], seed=0)
    off = malecns.model(tmp_path, table, [], seed=0, mirror_left_orns=False)
    on = malecns.model(tmp_path, table, [], seed=0, mirror_left_orns=True)
    for result in (default, off):
        assert result.ids is table.index
        assert not hasattr(result, "mirrored_orn_annotations")
        assert "mirror_left_orns" not in result.provenance
        for observed, expected in ((result.pre, pre), (result.post, post), (result.counts, counts)):
            assert observed.tobytes() == expected.tobytes()
    assert off.provenance == default.provenance
    assert on.mirrored_orn_annotations.index is on.ids
    assert "D-FLY-11 A, 2026-12-10" in on.provenance["mirror_left_orns"]["rule"]
    pd.testing.assert_frame_equal(table, original)


def test_copy_gets_left_odor_eight_hz_rest_and_configured_rest(graph):
    table = graph[0]
    extended, *_ = malecns.mirror_left_orns(*graph)
    rest_calls = []
    brain = SimpleNamespace(neuron_ids=tuple(extended.index), mirrored_orn_annotations=extended,
                            add_resting_firing=lambda *args: rest_calls.append(args))
    copied = copy_id("2")
    for odor in ((0.0, 0.0), (0.0, 0.01), (0.01, 0.0)):
        sense = OrnSense(annotation_loader=lambda _: table)
        sense.attach(brain, None)
        rates = sense.stimulus(StepContext(0.0, 0.02, None, None, None, odor))
        assert rates[copied] == rates["1"]
        if odor[0]:
            assert rates[copied] > 8 and rates["2"] == 8
        else:
            assert rates[copied] == 8
    rest, = RestingFiring.from_config([{"type": "ORN_DM1", "hz": 2, "source": "test"}], table)
    rest.attach(brain, None)
    assert rest_calls == [(tuple(extended.index[extended.cell_type.eq("ORN_DM1")]), 2.0)]
