from pathlib import Path

import pytest

from fly_reembodiment.brain import malecns
from fly_reembodiment.leg_senses import CLASSES, LEG_NAMES, LegSample, bind_cells, encode_window

DATASET = (
    Path(__file__).resolve().parents[1]
    / "runs/brain-feeding/native-controller-pilot/malecns-v1.0"
)


@pytest.fixture(scope="module")
def bindings():
    if not (DATASET / malecns.ANNOTATIONS).is_file():
        pytest.skip("pinned MaleCNS annotation data not downloaded")
    return bind_cells(malecns.annotations(DATASET))


def test_pinned_annotation_counts_by_leg_and_class(bindings):
    actual = {
        name: tuple(sum(len(bindings[leg][typ]) for typ in types) for leg in LEG_NAMES)
        for name, types in CLASSES.items()
    }
    # LF, LM, LH, RF, RM, RH. Club excludes mixed SApp23,SNpp56 labels.
    assert actual == {
        "hook": (4, 11, 10, 7, 17, 12),
        "claw": (4, 23, 23, 1, 18, 25),
        "club": (9, 31, 32, 4, 31, 31),
        "touch": (47, 0, 0, 37, 0, 0),
    }


@pytest.mark.parametrize(("speed", "typ"), [(100, "SNpp39"), (-100, "SNpp41"), (50, None), (-50, None)])
def test_hook_direction_and_strict_threshold(bindings, speed, typ):
    rates, _ = encode_window(bindings, {"lm": LegSample(60, speed)}, enabled=True, classes=("hook",))
    assert rates == (dict.fromkeys(bindings["lm"][typ], 50.0) if typ else {})


def test_claw_retains_last_direction_on_hold(bindings):
    def rate(speed, history=None):
        return encode_window(bindings, {"lf": LegSample(60, speed)}, history,
                             enabled=True, classes=("claw",))

    flexing, history = rate(-1)
    held, _ = rate(0, history)
    extending, _ = rate(1, history)
    assert held == flexing
    cell = bindings["lf"]["SNpp50"][0]
    assert flexing[cell] == pytest.approx(40 * 0.34)
    assert extending[cell] == pytest.approx(40 * 0.17)


def test_touch_train_bins_lift_off_and_restart(bindings):
    def window(contact, history=None):
        return encode_window(bindings, {"lf": LegSample(90, 0, contact)}, history,
                             enabled=True, classes=("touch",))

    observed, history = [], None
    cell = bindings["lf"]["SNta29"][0]
    for _ in range(26):
        rates, history = window(True, history)
        observed.append(rates.get(cell, 0))
    assert observed == [
        280, 280, 170, 60, 60, 40, 40, 30, 20, 20, 40, 40, 30,
        20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 0,
    ]
    _, history = window(True)
    rates, history = window(False, history)
    assert rates == {}
    rates, _ = window(True, history)
    assert rates == dict.fromkeys(bindings["lf"]["SNta29"], 280.0)


def test_off_is_empty_by_default(bindings):
    samples = {leg: LegSample(60, 150, True) for leg in LEG_NAMES}
    assert encode_window(bindings, samples) == ({}, {})
    assert encode_window(bindings, samples, enabled=False) == ({}, {})
