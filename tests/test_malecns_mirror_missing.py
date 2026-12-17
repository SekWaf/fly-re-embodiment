from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fly_reembodiment.brain.malecns import MIRROR_ID_OFFSET, mirror_missing_cells


def table():
    rows = [
        # id, type, somaSide, rootSide, group
        ("100", "ORN_X", None, "L", np.nan),
        ("101", "ORN_X", None, "L", np.nan),
        ("102", "ORN_X", None, "R", np.nan),
        ("103", "ORN_X", None, "R", np.nan),
        ("200", "LAL011", "L", None, 20.0),
        ("201", "LAL011", "R", None, 20.0),
        ("300", "MID", None, None, np.nan),
        ("400", "CB0683", "L", None, np.nan),
    ]
    frame = pd.DataFrame(rows, columns=["id", "type", "somaSide", "rootSide", "group"])
    frame["statusLabel"] = "Roughly traced"
    frame["instance"] = frame.type + "_" + frame.somaSide.fillna("")
    frame["side"] = frame.rootSide.fillna(frame.somaSide).map({"L": "left", "R": "right"})
    return frame.set_index("id")


def test_missing_right_cell_gets_mirrored_inputs_and_outputs():
    t = table()
    i = {name: k for k, name in enumerate(t.index)}
    # left CB0683: input from both left receptors (6 + 4) and the midline cell (-2);
    # output 9 onto the left LAL011
    pre = np.array([i["100"], i["101"], i["300"], i["400"], i["102"]], dtype=np.int32)
    post = np.array([i["400"], i["400"], i["400"], i["200"], i["201"]], dtype=np.int32)
    counts = np.array([6.0, 4.0, -2.0, 9.0, 1.0])
    ext, p, q, c, report = mirror_missing_cells(t, pre, post, counts)
    new_id = str(MIRROR_ID_OFFSET + 400)
    assert list(ext.index[-1:]) == [new_id] and ext.loc[new_id, "side"] == "right"
    assert ext.loc[new_id, "somaSide"] == "R" and len(ext) == len(t) + 1
    new = len(t)
    inputs = {ext.index[a]: w for a, b, w in zip(p, q, c) if b == new}
    outputs = {ext.index[b]: w for a, b, w in zip(p, q, c) if a == new}
    # left receptors' 10 synapses come from the right receptors, split evenly; midline kept
    assert inputs == pytest.approx({"102": 5.0, "103": 5.0, "300": -2.0})
    assert outputs == pytest.approx({"201": 9.0})
    # the original edges are untouched
    assert np.array_equal(p[: len(pre)], pre) and np.array_equal(c[: len(counts)], counts)
    assert report[0]["input_after"] == pytest.approx(report[0]["input_synapses"])
    assert report[0]["output_after"] == pytest.approx(report[0]["output_synapses"])


def test_types_present_on_both_sides_are_left_alone():
    t = table()
    pre = np.array([0], dtype=np.int32)
    post = np.array([4], dtype=np.int32)
    counts = np.array([1.0])
    ext, p, q, c, report = mirror_missing_cells(t, pre, post, counts, types=("LAL011",))
    assert ext is t and report == [] and len(p) == 1


@pytest.mark.parametrize(("setting", "expected"), ((None, True), (False, False)))
@pytest.mark.parametrize("extra", (None, ["AN05B007", "AVLP030"]))
def test_malecns_adds_the_missing_right_cb0683_by_default(monkeypatch, setting, expected, extra):
    from types import SimpleNamespace

    from fly_reembodiment.brain import malecns
    from fly_reembodiment.foraging import make_brain

    seen = {}
    brain = SimpleNamespace(neuron_ids=())
    monkeypatch.setattr(malecns, "annotations", lambda _: None)
    monkeypatch.setattr(malecns, "circuit", lambda _: {"readout_ids": []})
    monkeypatch.setattr(malecns, "model", lambda *args, **kwargs: seen.update(kwargs) or brain)
    config = {"connectome": "malecns-v1.0", "engine": "fast", "seed": 3}
    if setting is not None:
        config["malecns_mirror_missing"] = setting
    if extra is not None:
        config["malecns_mirror_extra"] = extra
    make_brain(config, Path("unused"))
    assert seen["mirror_missing"] is expected
    assert seen["mirror_extra"] == tuple(extra or ())


def test_malecns_extra_mirrors_append_the_expected_signed_edges(tmp_path, monkeypatch):
    from fly_reembodiment.brain import malecns

    t = table()
    for body, kind, side in (("500", "AN05B007", "left"), ("600", "AVLP030", "right")):
        t.loc[body] = t.loc["400"]
        t.loc[body, ["type", "side", "somaSide"]] = [kind, side, side[0].upper()]
    paths = {name: tmp_path / name for name in (malecns.CONNECTIONS, malecns.TRANSMITTERS)}
    pd.DataFrame({
        "body_pre": [100, 400, 101, 500, 103, 600],
        "body_post": [400, 200, 500, 200, 600, 201],
        "weight": [2, 8, 4, 9, 6, 11],
    }).to_feather(paths[malecns.CONNECTIONS])
    pd.DataFrame({
        "body": t.index.astype(int),
        "consensus_nt": ["gaba" if body in ("500", "600") else "acetylcholine" for body in t.index],
    }).to_feather(paths[malecns.TRANSMITTERS])
    monkeypatch.setattr(malecns, "checked_file", lambda dataset, name: paths[name])
    monkeypatch.setattr("fly_reembodiment.slots.acquire_brain_slot", lambda _: None)
    monkeypatch.setattr(malecns.FastBrain, "from_signed_counts", lambda *args, **kwargs: args)

    _, base_ids, _, base_pre, base_post, base_counts, base_provenance = malecns.model(
        tmp_path, t, [], seed=0, mirror_missing=True,
    )
    _, ids, _, pre, post, counts, provenance = malecns.model(
        tmp_path, t, [], seed=0, mirror_missing=True, mirror_extra=("AN05B007", "AVLP030"),
    )
    assert "mirror_extra" not in base_provenance
    assert provenance["mirror_missing"] == base_provenance["mirror_missing"]
    assert ids[:len(base_ids)].equals(base_ids)
    for modified, base in ((pre, base_pre), (post, base_post), (counts, base_counts)):
        np.testing.assert_array_equal(modified[:len(base)], base)

    edges = {(ids[a], ids[b]): val for a, b, val in zip(pre, post, counts)}
    for item, source, partner_inputs, output_partner, input_total, output_total in (
        (provenance["mirror_extra"]["added"][0], "500", ("102", "103"), "201", 4, 9),
        (provenance["mirror_extra"]["added"][1], "600", ("100", "101"), "200", 6, 11),
    ):
        new = str(MIRROR_ID_OFFSET + int(source))
        assert item["new"] == new and item["from"] == source
        assert item["new_side"] != t.loc[source, "side"]
        assert item["input_after"] == item["input_synapses"] == input_total
        assert item["output_after"] == item["output_synapses"] == output_total
        assert {a: val for (a, b), val in edges.items() if b == new} == dict.fromkeys(
            partner_inputs, input_total / 2
        )
        assert {b: val for (a, b), val in edges.items() if a == new} == {output_partner: -output_total}
