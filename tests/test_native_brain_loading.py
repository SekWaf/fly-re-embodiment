from types import SimpleNamespace

import numpy as np
import pandas as pd
import psutil
import pyarrow as pa
import pytest

from fly_reembodiment import slots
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
