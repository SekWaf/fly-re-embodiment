import json
from pathlib import Path

import numpy as np
import pytest

from fly_reembodiment.senses import (
    ExtraSenses,
    LaminaTemporalFilter,
    ommatidium_bands,
    validate_senses,
)

ROOT = Path(__file__).resolve().parents[1]

# Synthetic IDs, not biological data.
MANIFEST = {
    "vision": {
        "bands": 2,
        "eye_ids": {"left": [["L0"], ["L1"]], "right": [["R0"], ["R1"]]},
        "ocellar_ids": ["O"],
    },
    "taste": {"sugar_ids": ["S"], "water_ids": ["W"]},
    "feeding_ids": ["M"],
}


def test_ommatidium_bands_split_by_image_row_top_first():
    id_map = np.array([[1, 1], [2, 0], [3, 3], [4, 4]])
    assert ommatidium_bands(id_map, 2).tolist() == [0, 0, 1, 1]


def test_vision_drives_each_eye_band_by_its_brightness_and_ocelli_by_the_sky():
    senses = ExtraSenses(MANIFEST, ("smell", "vision"), np.array([0, 1]), 50.0)
    readouts = np.zeros((2, 2, 2))
    readouts[0, :, 0] = [1.0, 0.2]  # left eye: bright top, dark bottom (yellow channel)
    readouts[1, :, 1] = [0.6, 0.0]  # right eye (pale channel)
    rates = senses.encode(readouts, eating=False)
    assert rates == pytest.approx({"L0": 50.0, "L1": 10.0, "R0": 30.0, "R1": 0.0, "O": 40.0})
    assert np.allclose(senses.eye_light, [[1.0, 0.2], [0.6, 0.0]])


def test_eye_map_drives_each_photoreceptor_from_its_own_ommatidium():
    eye_map = {"L0": ["left", 1], "L1": ["left", 0], "R0": ["right", 0], "R1": ["right", 1]}
    senses = ExtraSenses(MANIFEST, ("smell", "vision"), np.array([0, 1]), 50.0, eye_map=eye_map)
    readouts = np.zeros((2, 2, 2))
    readouts[0, :, 0] = [1.0, 0.2]
    readouts[1, :, 1] = [0.6, 0.0]
    rates = senses.encode(readouts, eating=False)
    # L0 sits under left ommatidium 1 (0.2), L1 under 0 (1.0); ocelli still see the sky band
    assert rates == pytest.approx({"L0": 10.0, "L1": 50.0, "R0": 30.0, "R1": 0.0, "O": 40.0})


def test_lamina_encoder_silences_photoreceptors_and_fires_l_cells_for_dark_spots():
    # Synthetic: lamina cell "A" sees left ommatidium 0, "B" sees left 1, "C" right 0 and 1.
    lamina = {"A": ["left", [[0, 3]]], "B": ["left", [[1, 1]]], "C": ["right", [[0, 1], [1, 1]]]}
    senses = ExtraSenses(
        MANIFEST,
        ("smell", "vision"),
        np.array([0, 1]),
        50.0,
        lamina=lamina,
        lamina_rest_hz=30.0,
        lamina_gain=1.0,
    )
    readouts = np.zeros((2, 2, 2))
    readouts[0, :, 0] = [0.2, 0.6]  # left eye mean 0.4: A sees darker, B brighter
    readouts[1, :, 1] = [0.5, 0.5]  # right eye uniform
    rates = senses.encode(readouts, eating=False)
    assert rates["A"] == pytest.approx(30.0 * 1.5)  # contrast (0.4-0.2)/0.4 = +0.5
    assert rates["B"] == pytest.approx(30.0 * 0.5)
    assert rates["C"] == pytest.approx(30.0)
    assert all(rates[i] == 0.0 for i in ("L0", "L1", "R0", "R1", "O"))


def test_native_lamina_is_silent_for_uniform_light_and_local_to_one_eye():
    senses = ExtraSenses(
        MANIFEST,
        ("smell", "vision"),
        np.array([0, 1]),
        lamina={"A": ["left", [[0, 1]]], "B": ["right", [[0, 1]]]},
        lamina_contrast_only=True,
    )
    for illumination in (0.0, 0.5, 1.0):
        readouts = np.full((2, 2, 2), illumination)
        assert all(rate == 0.0 for rate in senses.encode(readouts, eating=False).values())

    readouts[0, 0] = 0.0
    rates = senses.encode(readouts, eating=False)
    assert rates["A"] == 30.0
    assert rates["B"] == 0.0


def test_temporal_lamina_preserves_polarity_kinetics_and_sustained_l3():
    trace = LaminaTemporalFilter(("L1", "L2", "L3", "L1"))
    neutral = np.zeros(4)
    assert np.allclose(trace.step(neutral, 0.02), neutral)
    change = np.array([1.0, 1.0, 1.0, -1.0])
    first = trace.step(change, 0.02)
    assert first[:2] == pytest.approx([1.0, 1.0])
    assert 0 < first[2] < 1 and first[3] < 0
    second = trace.step(change, 0.02)
    assert second[0] != pytest.approx(second[1])
    assert second[2] > first[2]
    for _ in range(30):
        last = trace.step(change, 0.02)
    assert last[0] < 0 and last[1] < 0 and last[2] == pytest.approx(1.0, abs=0.001)
    assert np.allclose(LaminaTemporalFilter(("L1", "L2")).step(np.zeros(2), 0.02), 0)
    with pytest.raises(ValueError, match="20 ms"):
        trace.step(change, 0.01)


def test_temporal_encoder_uses_motion_in_the_mapped_eye_only():
    senses = ExtraSenses(
        MANIFEST,
        ("smell", "vision"),
        np.array([0, 1]),
        lamina={"A": ["left", [[0, 1]]], "B": ["right", [[0, 1]]]},
        lamina_contrast_only=True,
        lamina_temporal_types=("L1", "L1"),
    )
    readouts = np.ones((2, 2, 2))
    assert not any(senses.encode(readouts, eating=False, dt_s=0.02).values())
    readouts[0, 0] = 0
    rates = senses.encode(readouts, eating=False, dt_s=0.02)
    assert rates["A"] == pytest.approx(30.0)
    assert rates["B"] == 0.0
    rates = senses.encode(readouts, eating=False, dt_s=0.02)
    assert rates["A"] == 0.0


def test_real_lamina_map_gives_l1_to_l3_their_own_eye():
    emap = json.loads((ROOT / "configs/circuits/eye_map_v783.json").read_text("utf-8"))
    lamina = emap["lamina_to_ommatidia"]
    assert len(lamina) > 2500
    assert all(v[0] in ("left", "right") and v[1] for v in lamina.values())
    assert all(0 <= o < 721 and c > 0 for v in lamina.values() for o, c in v[1])


def test_real_eye_map_covers_every_compound_eye_photoreceptor_once():
    emap = json.loads((ROOT / "configs/circuits/eye_map_v783.json").read_text("utf-8"))
    manifest = json.loads((ROOT / "configs/circuits/senses_v783.json").read_text("utf-8"))
    ids = [
        i
        for side in ("left", "right")
        for band in manifest["vision"]["eye_ids"][side]
        for i in band
    ]
    mapping = emap["photoreceptor_to_ommatidium"]
    assert set(mapping) == set(ids)
    sides = {
        i: side
        for side in ("left", "right")
        for b in manifest["vision"]["eye_ids"][side]
        for i in b
    }
    assert all(mapping[i][0] == sides[i] and 0 <= mapping[i][1] < 721 for i in ids)
    assert emap["checks"]["left"]["ommatidia_with_R7"] == emap["checks"]["left"]["R7"]


def test_taste_fires_only_while_eating():
    senses = ExtraSenses(MANIFEST, ("smell", "taste"), taste_rate_hz=100.0)
    assert senses.encode(None, eating=True) == {"S": 100.0, "W": 100.0}
    assert senses.encode(None, eating=False) == {"S": 0.0, "W": 0.0}


def test_senses_reject_bad_settings():
    with pytest.raises(ValueError, match="smell"):
        validate_senses(("vision",))
    with pytest.raises(ValueError, match="smell"):
        validate_senses(("smell", "touch"))
    with pytest.raises(ValueError, match="band map"):
        ExtraSenses(MANIFEST, ("smell", "vision"))
    with pytest.raises(ValueError, match="two eyes"):
        ExtraSenses(MANIFEST, ("smell", "vision"), np.array([0, 1])).encode(None, False)


def test_manifest_holds_real_eye_taste_and_feeding_neurons():
    manifest = json.loads((ROOT / "configs/circuits/senses_v783.json").read_text("utf-8"))
    eyes = manifest["vision"]["eye_ids"]
    assert [len(b) for b in eyes["left"]] == [1792, 1792, 1790]
    assert [len(b) for b in eyes["right"]] == [1737, 1736, 1735]
    every = [i for side in eyes.values() for band in side for i in band]
    every += manifest["vision"]["ocellar_ids"] + manifest["taste"]["sugar_ids"]
    every += manifest["taste"]["water_ids"]
    assert len(every) == len(set(every)) == 10_582 + 273 + 57 + 30
    assert "720575940660219265" in manifest["feeding_ids"]  # Shiu et al. 2024 MN9


def test_extra_input_reaches_the_brain_but_never_overrides_smell():
    from test_foraging import _brain_steering

    steering = _brain_steering({"10": 0.0, "11": 0.0, "20": 0.0, "21": 0.0})
    steering.drive(1.0, 1.0, 0.02, extra={"L0": 25.0})
    assert steering.brain.stimuli[-1]["L0"] == 25.0
    assert steering.brain.stimuli[-1]["1"] == 150.0
    with pytest.raises(ValueError, match="overlaps"):
        steering.drive(1.0, 1.0, 0.02, extra={"1": 5.0})


def test_eyes_see_the_current_food_patch_only_when_it_is_shown():
    from fly_reembodiment.physics import FlyGymBody

    with FlyGymBody(seed=0, vision=True, food_marks=[(6.0, 2.0, 0.8)]) as body:
        body.show_food(None)
        hidden = body.ommatidia()
        body.show_food(0)
        shown = body.ommatidia()
    assert shown.shape == (2, 721, 2)
    changed = np.abs(shown - hidden).max(axis=2) > 0.05
    assert changed[0].sum() > 0  # the left eye sees the patch ahead-left
    assert changed[1].sum() == 0  # the right eye does not


def test_wind_sense_matches_yorozu_four_directions():
    import math

    from fly_reembodiment.senses import WindSense

    ids = {(z, s): [f"{z}{s}"] for z in "CE" for s in ("left", "right")}
    sense = WindSense(ids, rate_hz=100.0)

    def on(bearing):
        return {k for k, v in sense.rates(bearing).items() if v > 1e-9}

    assert on(0.0) == {("E", "left"), ("E", "right")}  # from the front
    assert on(math.pi) == {("C", "left"), ("C", "right")}  # from behind
    assert on(math.pi / 2) == {("C", "left"), ("E", "right")}  # from the left
    assert on(-math.pi / 2) == {("C", "right"), ("E", "left")}  # from the right
    # world frame: wind from +y (left of a fly heading +x) is "from the left"
    stim = sense.stimulus(upwind_rad=math.pi / 2, yaw_rad=0.0)
    assert stim["Cleft"] > 0 and stim["Eright"] > 0 and stim["Cright"] == stim["Eleft"] == 0


def test_native_measured_wind_axis_changes_antennal_projection():
    import math
    from pathlib import Path

    import pandas as pd

    from fly_reembodiment.foraging import make_wind_sense

    annotations = pd.DataFrame({"cell_type": ["JO-CA1", "JO-ED1"] * 2,
                                "side": ["left", "left", "right", "right"]},
                               index=["Cleft", "Eleft", "Cright", "Eright"])
    config = {"wind_sense_hz": 100.0}
    reference = make_wind_sense(config, Path(), annotations)
    measured = make_wind_sense(config | {"native_measured_wind_axis": True}, Path(), annotations)
    bearing = math.radians(120)
    old = reference.stimulus(bearing, yaw_rad=0.0)
    new = measured.stimulus(bearing, yaw_rad=0.0)
    mirror = measured.stimulus(-bearing, yaw_rad=0.0)
    assert old["Eright"] > 0 and old["Cright"] == 0
    assert new["Cright"] > 0 and new["Eright"] == 0
    assert math.isclose(new["Cleft"], -100 * math.cos(math.radians(142)))
    assert mirror["Cleft"] == new["Cright"] and mirror["Cright"] == new["Cleft"]


def test_head_frame_wind_applies_the_actual_head_rotation():
    import math
    from types import SimpleNamespace

    from fly_reembodiment.parts import WindOnAntennae
    from fly_reembodiment.physics import FlyGymBody
    from fly_reembodiment.senses import WindSense

    ids = {(zone, side): [f"{zone}{side}"] for zone in "CE" for side in ("left", "right")}
    body = FlyGymBody.__new__(FlyGymBody)
    body._head_frame_body = 0
    # A 60-degree head pitch reduces horizontal wind along the head's forward axis by half.
    c, s = 0.5, math.sqrt(0.75)
    matrix = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    body.sim = SimpleNamespace(mj_data=SimpleNamespace(xmat=matrix.reshape(1, 9)))
    ctx = SimpleNamespace(body=body, wind_from_rad=0.0, obs=SimpleNamespace(yaw_rad=0.0))
    framed = WindOnAntennae(WindSense(ids, rate_hz=100.0), head_frame=True)
    standard = WindOnAntennae(WindSense(ids, rate_hz=100.0))
    level = standard.stimulus(ctx)
    assert framed.stimulus(ctx) == pytest.approx({cell: rate / 2 for cell, rate in level.items()})

    # A left turn of the head makes +Y wind frontal even if the thorax is still facing +X.
    rotated = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]])
    body.sim.mj_data.xmat = rotated.reshape(1, 9)
    ctx.wind_from_rad = math.pi / 2
    assert framed.stimulus(ctx) == pytest.approx(level, abs=1e-12)
    assert standard.stimulus(ctx)["Cleft"] > 0


def test_merge_rates_keeps_the_highest_rate():
    from fly_reembodiment.senses import merge_rates

    assert merge_rates({"a": 80.0, "b": 5.0}, {"a": 200.0}, {}) == {"a": 200.0, "b": 5.0}
