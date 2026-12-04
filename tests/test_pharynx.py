import pytest

from fly_reembodiment.pharynx import CibarialPump


def test_wet_expansion_and_later_compression_transport_liquid():
    pump = CibarialPump()

    assert pump.advance(pump.fill_time_s, fill_effort=1, empty_effort=0, mouth_wet=True) == 0
    assert pump.chamber == pump.liquid_in_chamber == pump.aspirated == 1
    assert pump.advance(pump.empty_time_s, fill_effort=0, empty_effort=1, mouth_wet=False) == 1
    assert pump.chamber == pump.liquid_in_chamber == 0
    assert pump.swallowed == pump.aspirated


def test_dry_expansion_and_contact_without_expansion_supply_no_liquid():
    pump = CibarialPump()
    pump.advance(pump.fill_time_s, fill_effort=1, empty_effort=0, mouth_wet=False)

    assert pump.chamber == 1
    assert pump.advance(0.4, fill_effort=0, empty_effort=0, mouth_wet=True) == 0
    assert pump.advance(pump.empty_time_s, fill_effort=0, empty_effort=1, mouth_wet=True) == 0
    assert pump.aspirated == pump.swallowed == 0


def test_partially_wet_stroke_conserves_liquid():
    pump = CibarialPump()
    pump.advance(pump.fill_time_s / 2, fill_effort=1, empty_effort=0, mouth_wet=False)
    pump.advance(pump.fill_time_s / 2, fill_effort=1, empty_effort=0, mouth_wet=True)

    assert pump.advance(pump.empty_time_s / 2, fill_effort=0, empty_effort=1, mouth_wet=True) == 0.25
    assert pump.swallowed + pump.liquid_in_chamber == pump.aspirated == 0.5
    assert pump.chamber == 0.5


def test_coactivation_does_not_force_a_pump_cycle():
    pump = CibarialPump()

    assert pump.advance(1.0, fill_effort=1, empty_effort=1, mouth_wet=True) == 0
    assert pump.chamber == pump.aspirated == 0


def test_bad_effort_cannot_mutate_state():
    pump = CibarialPump()

    with pytest.raises(ValueError, match="muscle efforts"):
        pump.advance(0.02, fill_effort=float("nan"), empty_effort=0, mouth_wet=True)
    assert pump.chamber == pump.aspirated == 0
