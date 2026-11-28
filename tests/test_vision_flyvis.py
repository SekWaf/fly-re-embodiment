"""FlyVis bridge tests that need no torch: a fake worker stands in for the FlyVis network."""

import io
import json
import sys
from pathlib import Path

import numpy as np
import pytest

from fly_reembodiment import flyvis_worker as worker
from fly_reembodiment.pipeline import StepContext
from fly_reembodiment.vision_flyvis import (
    ColumnMap,
    FlyVisClient,
    FlyVisSense,
    RateMap,
    hex_distance,
    input_permutation,
    ommatidia_uv,
)
from fly_reembodiment.vision_stimuli import looming_set, site_degrees

flygym = pytest.importorskip("flygym")
ID_MAP = Path(flygym.__file__).parent / "assets/model/neuromechfly/vision/ommatidia_id_map.npy"


@pytest.fixture(scope="module")
def omm_uv():
    return ommatidia_uv(np.load(ID_MAP))


def test_flygym_ommatidia_are_exactly_flyvis_lattice(omm_uv):
    assert omm_uv.shape == (721, 2)
    assert len({tuple(x) for x in omm_uv.tolist()}) == 721
    extent = np.maximum.reduce([abs(omm_uv[:, 0]), abs(omm_uv[:, 1]), abs(omm_uv.sum(1))])
    assert extent.max() == 15
    # neighbouring ommatidia (one pixel-column step) are neighbouring hexals
    assert hex_distance(0, 0, 1, 0) == 1


def test_non_hex_eye_is_refused():
    with pytest.raises(ValueError):
        ommatidia_uv(np.arange(1, 17).reshape(4, 4))


def test_protocol_round_trip_with_in_memory_pipes():
    ones = np.ones((2, 721), np.float32).tobytes()
    request = io.BytesIO()
    for kind, payload in ((worker.INIT, b"{}"), (worker.STEP, ones), (worker.QUIT, b"")):
        worker.write_message(request, kind, payload)
    request.seek(0)
    reply = io.BytesIO()
    assert worker.serve(request, reply, worker.FakeEngine) == 0
    reply.seek(0)
    kind, payload = worker.read_message(reply)
    assert kind == worker.OK and json.loads(payload)["n_nodes"] == 1442
    kind, payload = worker.read_message(reply)
    assert np.frombuffer(payload, np.float32).reshape(2, -1).max() == pytest.approx(0.5)


def test_worker_reports_errors_to_the_parent():
    request = io.BytesIO()
    worker.write_message(request, worker.STEP, b"\0\0\0\0")  # before INIT
    request.seek(0)
    reply = io.BytesIO()
    worker.serve(request, reply, worker.FakeEngine)
    reply.seek(0)
    kind, payload = worker.read_message(reply)
    assert kind == worker.ERROR and b"Error" in payload


def test_client_runs_a_hidden_child_process():
    with FlyVisClient(python=sys.executable, fake=True) as client:
        assert client.table["n_nodes"] == 1442
        out = client.step(np.full((2, 721), 0.8, np.float32))
        assert out.shape == (2, 1442) and out[0, 0] == pytest.approx(0.3)
        client.reset()
    assert client.proc is None


def make_sense(omm_uv, exclude=()):
    engine = worker.FakeEngine()
    table = worker.node_table(engine)
    engine.table = table
    l1_ids = [f"a{i}" for i in range(4)]
    cells = {
        "L1": {"ids": l1_ids, "eye": [0, 0, 1, 1], "u": [0, 1, 0, 1], "v": [0, 0, 0, 0]},
        "Mi1": {"ids": ["m0"], "eye": [0], "u": [0], "v": [0]},
    }
    rates = RateMap(20.0, 100.0, {"L1": 0.0, "Mi1": 0.0}, {"L1": 100.0, "Mi1": 100.0})
    return FlyVisSense(engine, ColumnMap(cells), rates, omm_uv, exclude=exclude)


class Body:
    def __init__(self, readouts):
        self.readouts = readouts

    def ommatidia(self):
        return self.readouts


def test_sense_turns_ommatidia_into_rates_by_column_and_eye(omm_uv):
    sense = make_sense(omm_uv)
    readouts = np.full((2, 721, 2), 0.5)
    where = {tuple(x): k for k, x in enumerate(omm_uv.tolist())}
    readouts[0, where[(0, 0)]] = 0.6  # left eye, column (0, 0), brighter by 0.1
    readouts[1, where[(1, 0)]] = 0.4  # right eye (pale channel), column (1, 0), darker
    rates = sense.stimulus(StepContext(0.0, 0.02, None, Body(readouts), None))
    assert rates["a0"] == pytest.approx(30.0, abs=1e-3)  # 20 + 100 * 0.1
    assert rates["a1"] == pytest.approx(20.0)
    assert rates["a3"] == pytest.approx(10.0, abs=1e-3)  # 20 - 100 * 0.1
    assert rates["m0"] == pytest.approx(10.0, abs=1e-3)  # Mi1 is the fake's negative
    assert sense.provenance.kind == "stand-in"
    assert sense.gain_provenance.kind == "hand-made"


def test_sense_exclusion_and_rate_floor(omm_uv):
    sense = make_sense(omm_uv, exclude=["a1"])
    readouts = np.zeros((2, 721, 2))  # black: L1 = -0.5 -> clipped at 0 Hz, left out
    rates = sense.stimulus(StepContext(0.0, 0.02, None, Body(readouts), None))
    assert "a1" not in rates and "a0" not in rates
    assert rates["m0"] == pytest.approx(70.0, abs=1e-3)


def test_frames_follow_flyvis_input_order(omm_uv):
    sense = make_sense(omm_uv)
    readouts = np.zeros((2, 721, 2))
    readouts[:, :, 0] = np.arange(721) / 721
    frames = sense.frames(readouts)
    assert np.allclose(frames[0], np.arange(721)[sense.perm] / 721)
    perm = input_permutation([0, 1], [0, 0], omm_uv)
    assert (omm_uv[perm] == [[0, 0], [1, 0]]).all()


def test_looming_set_has_the_three_stimuli():
    xy = site_degrees(
        *np.array([(u, v) for u in range(-15, 16) for v in range(-15, 16) if abs(u + v) <= 15]).T
    )
    s = looming_set(xy)
    dark = {k: (v < 0.25).sum(1) for k, v in s.items()}
    assert dark["loom"][-1] > 10 * dark["loom"][0]
    assert (dark["recede"] == dark["loom"][::-1]).all()
    assert (dark["static"] == dark["loom"][-1]).all()
