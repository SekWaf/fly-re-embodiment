import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cad"))
from analysis import evaluate, forward, inverse, static_torques

CFG = json.loads((ROOT / "design.json").read_text())


def test_kinematics_roundtrip():
    for q in [(-15, -85), (-25, -100), (0, -75)]:
        p = forward(*q, CFG)
        assert inverse(*p, CFG) == pytest.approx(q)


def test_unreachable_is_rejected():
    with pytest.raises(ValueError):
        inverse(1000, 0, CFG)


def test_force_direction_and_self_weight_are_explicit():
    torques = static_torques(-15, -85, 0, CFG)
    assert torques[0] > 0 and torques[1] > 0
    with pytest.raises(ValueError):
        static_torques(-15, -85, -1, CFG)


def test_loaded_range_and_extended_posture_not_equivalent():
    report = evaluate(CFG)
    assert report["neutral"]["foot_x_from_hip_mm"] < 55
    assert report["loaded_grid"]["max_hip_torque_Nm"] < 0.184
    assert report["full_extension_2N"]["hip_torque_Nm"] > 0.184
    assert report["physical_validation"] is False
