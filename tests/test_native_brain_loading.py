import hashlib
from types import SimpleNamespace

import numpy as np
import pandas as pd
import psutil
import pyarrow as pa
import pytest

from fly_reembodiment import slots
from fly_reembodiment.brain import fast
from fly_reembodiment.brain.malecns import _signed_connections


def test_signed_connections_keep_source_order_across_batches():
    first = pa.record_batch(
        {
            "body_pre": [300, 200, 900, 100],
            "body_post": [200, 100, 100, 900],
            "weight": [5, 3, 9, 2],
        }
    )
    second = pa.record_batch(
        {"body_pre": [100, 300, 200], "body_post": [100, 100, 300], "weight": [4, 8, 6]}
    )
    out = pa.BufferOutputStream()
    with pa.ipc.new_file(out, first.schema) as writer:
        writer.write_batch(first)
        writer.write_batch(second)
    pre, post, signed, unspecified = _signed_connections(
        pa.ipc.open_file(out.getvalue()), pd.Index([100, 200, 300]), np.array([1, 0, -1])
    )

    np.testing.assert_array_equal(pre, [2, 0, 2])
    np.testing.assert_array_equal(post, [1, 0, 0])
    np.testing.assert_array_equal(signed, [-5.0, 4.0, -8.0])
    assert pre.dtype == post.dtype == np.dtype("int32")
    assert unspecified == 2


def test_compact_brain_graph_matches_dense_order_weights_and_checkpoints(tmp_path, monkeypatch):
    monkeypatch.setenv("FLY_BRAIN_SLOTS", "0")
    monkeypatch.setattr(fast, "EDGE_BLOCK_ROWS", 3)
    ids = ["10", "20", "30", "40"]
    pre = np.array([2, 0, 2, 3, 0, 2, 2], dtype=np.int32)
    post = np.array([0, 3, 1, 0, 1, 3, 1], dtype=np.int32)
    counts = np.array([-3.0, 12.0, 9.0, 18.0, 7.0, -5.0, 1.0])

    def build():
        return fast.FastBrain.from_signed_counts(
            tmp_path, ids, ids, pre, post, counts, {"kind": "synthetic"}
        )

    sparse = build()
    reference_order = np.argsort(pre, kind="stable")
    assert sparse._order.dtype == np.int32
    np.testing.assert_array_equal(sparse._order, reference_order)
    np.testing.assert_array_equal(sparse._csr_post, post[reference_order])
    np.testing.assert_array_equal(sparse._indptr, [0, 2, 2, 6, 7])
    before_sync = sparse._csr_w

    selected_rows = [0, 3, 5]
    selected_factors = [0.0, 2.0, 3.25]
    sparse.scale_weight_rows(selected_rows, selected_factors, label="test")
    dense = build()
    factors = np.ones(len(pre))
    factors[selected_rows] = selected_factors
    dense.scale_all_weights(factors, label="test")

    assert sparse._csr_w is before_sync
    np.testing.assert_array_equal(sparse._csr_w, (counts * fast.W_SCALE_MV * factors)[reference_order])
    assert sparse.metadata["scaled_connections"] == dense.metadata["scaled_connections"]
    initial = sparse.get_state()
    expected_sha = hashlib.sha256(dense._w.tobytes()).hexdigest()
    assert initial["weights_sha256"] == expected_sha
    stimulus = {"10": 250.0, "30": 100.0}
    sparse.watch_spike_times(["10", "20"])
    sparse.step(0.08, stimulus)
    dense.set_state(initial)
    dense.step(0.08, stimulus)
    np.testing.assert_array_equal(sparse.last_all_counts, dense.last_all_counts)
    np.testing.assert_array_equal(sparse._v, dense._v)
    assert sparse.last_spike_times_s["10"]
    for cell, times in sparse.last_spike_times_s.items():
        assert times == tuple(sorted(set(times)))
        assert len(times) == dense.last_spike_counts[cell]
        assert all(0 <= offset < 0.08 for offset in times)

    saved = sparse.get_state()
    dense.watch_spike_times(["10", "20"])
    dense.set_state(saved)
    assert dense.last_spike_times_s == sparse.last_spike_times_s
    sparse.reset()
    assert sparse.last_spike_times_s == {"10": (), "20": ()}


@pytest.mark.parametrize(("physical", "commit", "expected"), [(25, 13, 13), (13, 25, 13)])
def test_windows_slot_headroom_uses_the_tighter_memory_limit(
    monkeypatch, physical, commit, expected
):
    monkeypatch.setattr(slots, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(
        psutil, "virtual_memory", lambda: SimpleNamespace(available=physical * 2**30)
    )
    monkeypatch.setattr(slots, "_windows_commit_available", lambda: commit * 2**30)

    assert slots._free_gb() == expected


def test_lower_slot_headroom_requires_a_single_worker(monkeypatch):
    monkeypatch.delenv("FLY_BRAIN_SLOTS", raising=False)
    monkeypatch.setattr(slots, "_held", [])
    monkeypatch.setenv("FLY_BRAIN_MAX_CONCURRENT", "2")
    with pytest.raises(ValueError, match="single worker"):
        slots.acquire_brain_slot(min_free_gb=12.0)
