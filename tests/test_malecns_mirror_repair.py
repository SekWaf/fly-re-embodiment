import numpy as np
import pandas as pd

from fly_reembodiment.brain.malecns import mirror_repair_edges


def table():
    rows = [
        # id, type, somaSide, rootSide, group
        ("pL", "IN", "L", None, 1.0),
        ("pR", "IN", "R", None, 1.0),
        ("mid", "IN", None, None, np.nan),
        ("mL", "MN7", "L", None, 7.0),
        ("mR", "MN7", "R", None, 7.0),
        ("nL", "MN9", "L", None, 9.0),
        ("nR", "MN9", "R", None, 9.0),
    ]
    frame = pd.DataFrame(rows, columns=["id", "type", "somaSide", "rootSide", "group"])
    frame["statusLabel"] = "Roughly traced"
    return frame.set_index("id")


def test_under_traced_motor_gets_mirrored_twin_inputs():
    t = table()
    i = {name: k for k, name in enumerate(t.index)}
    # mL: 10 from pL (ipsi), 4 from pR (contra), -2 from midline; mR only 1 from pR
    # MN9 pair is balanced and must stay untouched
    pre = np.array([i["pL"], i["pR"], i["mid"], i["pR"], i["pL"], i["pR"]], dtype=np.int32)
    post = np.array([i["mL"], i["mL"], i["mL"], i["mR"], i["nL"], i["nR"]], dtype=np.int32)
    counts = np.array([10.0, 4.0, -2.0, 1.0, 5.0, 5.0])
    new_pre, new_post, new_counts, report = mirror_repair_edges(t, pre, post, counts)
    assert [r["cell"] for r in report] == ["mR"]
    into_mr = {
        t.index[p]: w for p, q, w in zip(new_pre, new_post, new_counts) if q == i["mR"]
    }
    assert into_mr == {"pR": 10.0, "pL": 4.0, "mid": -2.0}
    assert report[0]["input_after"] == 16.0
    # every other edge kept unchanged
    others = [(p, q, w) for p, q, w in zip(new_pre, new_post, new_counts) if q != i["mR"]]
    assert sorted(others) == sorted(
        (p, q, w) for p, q, w in zip(pre, post, counts) if q != i["mR"]
    )


def test_balanced_graph_is_unchanged():
    t = table()
    i = {name: k for k, name in enumerate(t.index)}
    pre = np.array([i["pL"], i["pR"]], dtype=np.int32)
    post = np.array([i["mL"], i["mR"]], dtype=np.int32)
    counts = np.array([3.0, 2.0])
    out = mirror_repair_edges(t, pre, post, counts)
    assert out[3] == []
    assert out[0] is pre and out[2] is counts
