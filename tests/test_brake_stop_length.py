"""Opt-in stop length for the foot-on-sugar stop: each stop ends after a length drawn from real
flies' stops next to sugar; the fly then walks until every foot has left, and the stop re-arms."""

import math

import pytest

from fly_reembodiment.feeding import LegSugarBrake

STOP = {"median": 2.84, "sigma": 0.95, "min": 1.0}


def run(brake, feet_by_time, dt=0.02, until=20.0):
    out = []
    for k in range(round(until / dt)):
        t = k * dt
        brake.feel(t, feet_by_time(t), "sugar")
        out.append((t, brake.active))
    return out


def test_without_stop_length_the_stop_lasts_while_a_foot_is_on():
    b = LegSugarBrake(0.15, 0.5)
    rows = run(b, lambda t: ["lm"] if t >= 1.0 else [])
    assert all(a for t, a in rows if t >= 1.0)


def test_stop_ends_after_its_drawn_length_and_re_arms_after_the_feet_leave():
    b = LegSugarBrake(0.15, 0.5, stop_s=STOP, seed=3)
    on = lambda t: ["lm"] if 1.0 <= t < 12.0 or t >= 14.0 else []
    rows = run(b, on)
    ends = [t for (t, a), (_, prev) in zip(rows[1:], rows[:-1], strict=True) if prev and not a]
    starts = [t for (t, a), (_, prev) in zip(rows[1:], rows[:-1], strict=True) if a and not prev]
    assert starts[0] == pytest.approx(1.0)
    first = ends[0] - starts[0]
    assert first >= 1.0 - 1e-9 and math.isfinite(first)
    assert not any(a for t, a in rows if starts[0] + first + 0.05 < t < 12.0)  # walks while on
    assert any(a for t, a in rows if t >= 14.0)  # a new stop after the feet left and came back


def test_lengths_follow_the_measured_distribution():
    lengths = []
    for seed in range(400):
        b = LegSugarBrake(0.15, 0.5, stop_s=STOP, seed=seed)
        b.feel(0.0, ["lf"], "sugar")
        lengths.append(b.limit_s)
    lengths.sort()
    assert min(lengths) >= 1.0
    assert 2.4 < lengths[len(lengths) // 2] < 3.3  # real median 2.84 s


def test_bad_stop_length_spec_is_refused():
    with pytest.raises(ValueError):
        LegSugarBrake(0.15, 0.5, stop_s={"median": 2.84})
