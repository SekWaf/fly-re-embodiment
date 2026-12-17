import numpy as np
import pandas as pd
import pytest

from fly_reembodiment.brain.malecns import MIRROR_ID_OFFSET, mirror_antenna_wind_cells


def table():
    rows = [
        # id, type, somaSide, rootSide, group
        ("10", "JO-EV1", None, "L", np.nan),
        ("11", "JO-CM", None, "L", np.nan),
        ("12", "JO-EV1", None, "R", np.nan),
        ("13", "JO-A1", None, "L", np.nan),   # not a wind cell: not copied
        ("200", "WED004", "L", None, 20.0),
        ("201", "WED004", "R", None, 20.0),
        ("300", "MID", None, None, np.nan),
    ]
    frame = pd.DataFrame(rows, columns=["id", "type", "somaSide", "rootSide", "group"])
    frame["statusLabel"] = "RT Hard to trace"
    frame["instance"] = frame.type + "_" + frame.rootSide.fillna(frame.somaSide).fillna("")
    frame["side"] = frame.rootSide.fillna(frame.somaSide).map({"L": "left", "R": "right"})
    return frame.set_index("id")


def test_left_wind_cells_get_right_copies_with_mirrored_partners():
    t = table()
    i = {name: k for k, name in enumerate(t.index)}
    # left E -> left WED004 (8), left E -> left C (3), midline -> left E (-2), left A -> left WED004 (5)
    pre = np.array([i["10"], i["10"], i["300"], i["13"]], dtype=np.int32)
    post = np.array([i["200"], i["11"], i["10"], i["200"]], dtype=np.int32)
    counts = np.array([8.0, 3.0, -2.0, 5.0])
    ext, p, q, c, report = mirror_antenna_wind_cells(t, pre, post, counts)
    e_new, c_new = str(MIRROR_ID_OFFSET + 10), str(MIRROR_ID_OFFSET + 11)
    assert list(ext.index[-2:]) == [e_new, c_new] and report["copies"] == 2
    assert ext.loc[e_new, "side"] == "right" and ext.loc[e_new, "rootSide"] == "R"
    k = {name: n for n, name in enumerate(ext.index)}
    edges = {(ext.index[a], ext.index[b]): w for a, b, w in zip(p[len(pre):], q[len(pre):], c[len(pre):])}
    # outputs go to the right WED004; the E->C edge goes to the C copy; midline input kept (no side)
    assert edges == pytest.approx({(e_new, "201"): 8.0, (e_new, c_new): 3.0, ("300", e_new): -2.0})
    assert np.array_equal(p[: len(pre)], pre) and np.array_equal(c[: len(counts)], counts)
    assert report["synapses_partner_kept_same_side"] == 0.0
    assert k[e_new] == len(t)


def test_unmatched_sided_partner_is_kept_and_counted():
    t = table().drop(index="201")  # right WED004 missing: left WED004 has no counterpart
    i = {name: k for k, name in enumerate(t.index)}
    pre = np.array([i["10"]], dtype=np.int32)
    post = np.array([i["200"]], dtype=np.int32)
    ext, p, q, c, report = mirror_antenna_wind_cells(t, pre, post, np.array([4.0]))
    assert report["synapses_partner_kept_same_side"] == 4.0
    assert (ext.index[p[-1]], ext.index[q[-1]]) == (str(MIRROR_ID_OFFSET + 10), "200")
