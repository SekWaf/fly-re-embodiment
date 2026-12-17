"""CPU engineering probes, no behavioural inference. Run in project root."""

import json
from types import SimpleNamespace

from runtime import HERE, RateBrain, torch

# isort: split
import numpy as np
import pandas as pd
import scipy.sparse as sp

from fly_reembodiment.rate_loop import Effectors, Orders, meal


def split(seed):
    rng = np.random.default_rng(seed)
    n = 12
    w = SimpleNamespace(
        W=sp.csr_matrix(rng.normal(size=(n, n)).astype("f")),
        type_index=np.arange(n),
        types=list(range(n)),
    )
    m = RateBrain(w, device="cpu", dt=0.005, scale=0.1, pre_gain=True)
    ext = torch.tensor(rng.uniform(-20, 20, size=(n, 4)), dtype=torch.float32)
    ext[-1] = 300
    idx = torch.tensor([0, 1])
    X = torch.tensor([[0.0, 70.0, 0.0, 70.0], [0.0, 0.0, 70.0, 70.0]])
    compact = RateBrain(w, device="cpu", dt=0.005, scale=0.1, pre_gain=True, inference_only=True)
    compact.load_state_dict(m.state_dict())
    with torch.no_grad():
        single, trace, raw = m(
            ext, 12, record=torch.arange(n), clamp=(idx, X), avg_last=12, return_voltage=True
        )
        _, reference = m(ext, 12, record=torch.arange(n), clamp=(idx, X))
        assert torch.equal(trace, reference)
        v = None
        parts = []
        for _ in range(3):
            y, _, v = m(ext, 4, clamp=(idx, X), voltage=v, return_voltage=True, avg_last=4)
            parts.append(y)
        assert torch.equal(trace[:, idx], X.expand(12, -1, -1)) and all(
            torch.equal(part[idx], X) for part in parts
        )
        assert torch.equal(raw, v)
        state = None
        batch_errors = []
        for new in (X, X.flip(0), X.flip(1), torch.zeros_like(X)):
            kwargs = {"clamp": (idx, new), "voltage": state, "return_voltage": True, "avg_last": 4}
            y, _, voltage = m(ext, 4, **kwargs)
            assert torch.equal(y[idx], new)
            cy, _, cv = compact(ext, 4, **kwargs)
            assert torch.equal(cy[idx], new) and torch.equal(cy, y) and torch.equal(cv, voltage)
            for j in range(4):
                sl = slice(j, j + 1)
                col, _, end = compact(
                    ext[:, sl],
                    4,
                    clamp=(idx, new[:, sl]),
                    voltage=None if state is None else state[:, sl],
                    return_voltage=True,
                    avg_last=4,
                )
                assert torch.equal(col[idx], new[:, sl])
                for observed, expected in [(col, y[:, sl]), (end, voltage[:, sl])]:
                    torch.testing.assert_close(observed, expected, atol=1e-5, rtol=1e-5)
                    batch_errors.append(float((observed - expected).abs().max()))
            state = voltage
        print(seed, "max column discrepancy", max(batch_errors))
        for new in (X, X.flip(0), X.flip(1), torch.zeros_like(X)):
            prev = v.clamp(0, 200).index_copy(0, idx, new)
            ref = v + 0.25 * (-v + 0.1 * (torch.from_numpy(w.W.toarray()) @ prev) + ext)
            rate, _, next_v = m(ext, 1, clamp=(idx, new), voltage=v, return_voltage=True)
            assert torch.equal(rate[idx], new)
            torch.testing.assert_close(next_v, ref, atol=1e-5, rtol=1e-5)
        final = v.clamp(0, 200).index_copy(0, idx, X)
        err = torch.stack(
            [(single - torch.stack(parts).mean(0)).abs().max(), (final - trace[-1]).abs().max()]
        )
        assert v.min() < 0 and v.max() > 200
    try:
        compact(ext, 12, clamp=(idx, X), avg_last=12)[0].sum().backward()
    except RuntimeError as exc:
        assert "inference only" in str(exc)
    else:
        raise AssertionError("Unexpected compact gradient")
    loss = m(ext, 12, clamp=(idx, X), avg_last=12, leak_grad=0.1)[0].sum()
    loss.backward()
    assert all(torch.isfinite(p.grad).all() and p.grad.norm() > 0 for p in m.parameters())
    return err.numpy()


def motor(seed):
    rng = np.random.default_rng(seed)
    names = ["DNa01", "DNa02", "DNg97", "DNg100", "MN11D", "MN9", "CvN7"]
    idx = pd.Index([str(i) for i in range(14)])
    c = {
        "steering_ids": {"left": ["0", "2"], "right": ["1", "3"]},
        "pump_motor_ids": ["8", "9"],
        "proboscis_motor_ids": ["10", "11"],
    }
    p = SimpleNamespace(
        circuit=c,
        index=idx,
        typ=np.repeat(names, 2),
        side=np.tile(["left", "right"], 7),
        positions=idx.get_indexer,
    )
    calibration = json.loads((HERE / "calibration.json").read_text())
    gain = rng.uniform(6, 10)
    orders = []
    for arm in ("stopped", "same", "left", "right"):
        e, cut = Effectors(p, calibration), Effectors(p, calibration)
        r = np.zeros(14)
        if arm != "stopped":
            r[4:8] = 4.0
        r[2:4] = 12.0
        if arm == "left":
            r[2] += gain
        if arm == "right":
            r[3] += gain
        for i in range(20):
            order = e.decode(r, i * 0.02)
            disconnected = cut.decode(r, i * 0.02, cut_yaw=True)
            assert disconnected.drive == (sum(order.drive) / 2,) * 2
            assert not order.eat
        orders.append(order.drive)
    assert orders[0] == (0.0, 0.0) and orders[1][0] == orders[1][1] > 0
    assert orders[2][0] < orders[2][1] and orders[2] == orders[3][::-1]
    for active in (False, True):
        for start in (False, True):
            for end in (False, True):
                assert meal(Orders(eat=active), start, end) == (active and start and end)
    r[8:10] = 20.0
    for i in range(10):
        order = e.decode(r, 0.4 + i * 0.02)
    assert order.eat
    return orders[2][1] - orders[2][0]


if __name__ == "__main__":
    x = np.array([[*split(s), motor(s)] for s in range(710, 714)])
    print("mean error, terminal error, mirrored drive contrast. n=4")
    print(x, "mean", x.mean(0), "sample sd", x.std(0, ddof=1))
    assert (x[:, :2] <= 1e-5).all()
