from dataclasses import asdict
import json

import pytest

from fly_reembodiment.leg_feedback import LegMechanosensation
from fly_reembodiment.leg_senses import DRIVEN_TYPES, LEG_NAMES, LegSample, encode_window
from fly_reembodiment.physics import FlyGymBody
from fly_reembodiment.pipeline import StepContext


def test_live_windows_match_replay_of_recorded_body_steps():
    bindings = {leg: {typ: (f"{leg}:{typ}",) for typ in DRIVEN_TYPES} for leg in LEG_NAMES}
    sense = LegMechanosensation(bindings)
    replay_history = {}
    with FlyGymBody(seed=0, render=False, vision=False) as body:
        body.enable_leg_sampling()
        for window in range(4):
            ctx = StepContext(window * 0.02, 0.02, body.observe(), body, None)
            live = sense.stimulus(ctx)
            recorded = json.loads(json.dumps({leg: asdict(s) for leg, s in sense.samples.items()}))
            replay_samples = {leg: LegSample(**sample) for leg, sample in recorded.items()}
            replay, replay_history = encode_window(bindings, replay_samples, replay_history, enabled=True)
            assert live == replay
            assert sense.history == replay_history
            if window == 0:
                assert all(not s.tarsus_contact for s in replay_samples.values())
                assert all("SNta29" not in cell for cell in live)
            elif window == 1:
                # The first walking step supplies contact only to the next brain window.
                assert live["lf:SNta29"] == live["rf:SNta29"] == 280

            body.advance(ctx.dt, (1.0, 1.0))
            sense.sample_body(body)
        fresh_trial = LegMechanosensation(bindings)
        assert fresh_trial.history == {} and fresh_trial.samples is None

        # Compare the final live kinematics to the existing body-only recorder,
        # which refreshes full forward dynamics on its own scratch MjData.
        import runpy
        from pathlib import Path

        import numpy as np

        capture = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/capture_leg_trace.py"))
        recorder = capture["LegSampler"](body)
        reference = {
            "joint_angle_rad": np.zeros((1, 6, 11)),
            "joint_velocity_rad_s": np.zeros((1, 6, 11)),
            "feti_angle_rad": np.zeros((1, 6)),
            "feti_rate_rad_s": np.zeros((1, 6)),
            "body_position_mm": np.zeros((1, 3)),
            "body_heading_rad": np.zeros(1),
            "contact_force_xyz_un": np.zeros((1, 6, 6, 3)),
            "contact": np.zeros((1, 6, 6), dtype=bool),
        }
        recorder.record(reference, 0)
        assert [s.angle_deg for s in sense.samples.values()] == pytest.approx(
            np.degrees(reference["feti_angle_rad"][0])
        )
        assert [s.rate_deg_s for s in sense.samples.values()] == pytest.approx(
            np.degrees(reference["feti_rate_rad_s"][0])
        )
