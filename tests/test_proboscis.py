"""Movable proboscis: the readout on synthetic spikes, the contact rule, and the real body."""

import numpy as np
import pytest

from fly_reembodiment import proboscis as pb
from fly_reembodiment.feeding import LabellumTasteSense
from fly_reembodiment.foraging import FoodPatch, validate_food_config
from fly_reembodiment.mouth_geometry import labellar_surface_wet
from fly_reembodiment.pipeline import ReadoutContext, StepContext


def _read(part, spikes_per_step, steps, dt=0.02):
    ids = part.ids
    out = 0.0
    for k in range(steps):
        ctx = ReadoutContext(k * dt, dt, False, {ids[0]: spikes_per_step})
        out = part.read({}, ctx)["proboscis"]
    return out


def test_surface_contact_includes_the_side_of_a_lobe_at_the_patch_edge():
    axes = np.diag([0.1, 0.1, 0.1]).tolist()
    lobes = [
        {"center_mm": [0.15, 0, 0.1], "axes_mm": axes},
        {"center_mm": [2, 0, 0.1], "axes_mm": axes},
    ]
    # The lowest point of each lobe is outside the footprint. The first lobe's
    # lower cap nevertheless intersects the deeper film at the patch edge.
    assert not labellar_surface_wet(lobes, (0, 0), 0.1, 0.01)
    assert labellar_surface_wet(lobes, (0, 0), 0.1, 0.02)
    assert not labellar_surface_wet(lobes, (0, 0), 0.01, 0.2)


def test_extension_follows_motor_neuron_spikes_and_springs_back():
    part = pb.ProboscisReadout(["a", "b"])
    assert _read(part, 0, 20) == 0.0  # silent neurons: retracted
    up = _read(part, 3, 50)  # 3 spikes per 20 ms = 150 Hz, far above full_rate_hz
    assert up > 0.95
    down = _read(part, 0, 100)
    assert down < 0.05 and part.row()["proboscis_extension"] == pytest.approx(down, abs=1e-4)
    mid = pb.ProboscisReadout(["a"])  # 1 spike per 20 ms = 50 Hz > 40 Hz: also full
    assert _read(mid, 1, 100) > 0.95
    low = pb.ProboscisReadout(["a"], full_rate_hz=500.0)
    assert 0.0 < _read(low, 1, 100) < 0.2  # graded, not on/off
    part.reset()
    assert part.extension == 0.0


def test_frozen_control_never_moves_and_bad_constants_rejected():
    part = pb.ProboscisReadout(["a"], frozen=True)
    assert _read(part, 5, 50) == 0.0
    with pytest.raises(ValueError):
        pb.ProboscisReadout([])
    with pytest.raises(ValueError):
        pb.ProboscisReadout(["a"], rise_s=0.0)
    assert part.provenance.kind == "brain" and "hand-set" in part.provenance.what


def test_joint_targets_use_the_flybody_swing_sizes_and_clip():
    assert np.allclose(pb.proboscis_targets(0.0), 0.0)
    full = pb.proboscis_targets(1.0)
    assert full[0] == pytest.approx(-1.24) and full[1] == pytest.approx(1.59)
    assert np.allclose(pb.proboscis_targets(7.0), full)
    assert np.allclose(pb.proboscis_targets(-1.0), 0.0)


def test_leg_drive_extends_on_sugar_feet_only_and_holds():
    drive = pb.LegProboscisDrive(level=1.0, hold_s=0.5)
    drive.feel(0.0, [], "sugar")
    assert drive.extension(0.2) == 0.2 and not drive.active
    drive.feel(0.1, ["lf"], "bitter")  # bitter or plain food does not start it
    assert not drive.active
    drive.feel(0.2, ["lf"], "sugar")
    assert drive.active and drive.extension(0.2) == 1.0
    drive.feel(0.5, [], "sugar")  # held 0.5 s after the last foot left
    assert drive.active
    drive.feel(0.8, [], "sugar")
    assert not drive.active and drive.row() == {"leg_proboscis_drive": False}
    assert drive.provenance.kind == "stand-in"
    with pytest.raises(ValueError):
        pb.LegProboscisDrive(level=0.0, hold_s=0.5)
    assert pb.make_leg_drive({}) is None
    assert pb.make_leg_drive({"proboscis_leg_extension": {"level": 1, "hold_s": 0.5}}).level == 1.0
    with pytest.raises(ValueError):
        pb.make_leg_drive({"proboscis_leg_extension": {"level": 1, "hold_s": 0.5, "x": 1}})


class _TipBody:
    proboscis = True

    def __init__(self, x, y, z):
        self.tip = np.array([x, y, z])

    def labellum_tip_mm(self):
        return self.tip


def test_taste_contact_uses_the_real_tip_and_its_height():
    sense = LabellumTasteSense(["s"], [], touch_height_mm=0.7)
    food = FoodPatch(0.0, 0.0, 0.8)

    def ctx(body):
        return StepContext(0.0, 0.02, None, body, food)

    assert sense.stimulus(ctx(_TipBody(0.5, 0.0, 0.5))) == {"s": 50.0}
    assert sense.stimulus(ctx(_TipBody(0.5, 0.0, 1.2))) == {}  # held too high
    assert sense.stimulus(ctx(_TipBody(1.5, 0.0, 0.1))) == {}  # beside the food
    assert sense.row()["labellum_height_mm"] == pytest.approx(0.1)
    import json

    json.dumps(sense.row(), allow_nan=False)  # rows go to trace.jsonl: plain Python types only
    old = LabellumTasteSense(["s"], [])  # default: height ignored, rows unchanged
    assert old.stimulus(ctx(_TipBody(0.5, 0.0, 1.2))) == {"s": 50.0}
    assert "labellum_height_mm" not in old.row()


def test_config_needs_brain_eating_and_is_off_by_default():
    base = {
        "foods_mm": [[3.0, 0.0]],
        "coupling_s": 0.02,
        "max_duration_s": 1.0,
        "odor_length_mm": 2.0,
        "reach_mm": 1.3,
        "eat_s": 0.4,
        "steering": "brain",
        "rate_max_hz": 150.0,
        "steer_scale_hz": 50.0,
        "steer_tau_s": 0.1,
    }
    validate_food_config(base)
    with pytest.raises(ValueError, match="proboscis needs eating_rule"):
        validate_food_config(base | {"proboscis": True})
    validate_food_config(base | {"proboscis": True, "eating_rule": "brain"})
    with pytest.raises(ValueError, match="needs proboscis"):
        validate_food_config(base | {"proboscis_leg_extension": {"level": 1, "hold_s": 0.5}})
    with pytest.raises(ValueError, match="touch_height"):
        validate_food_config(
            base | {"proboscis": True, "eating_rule": "brain", "proboscis_touch_height_mm": -1}
        )


@pytest.mark.integration
def test_real_body_extends_the_proboscis_forward_and_down_and_springs_back():
    from fly_reembodiment.physics import FlyGymBody

    with FlyGymBody(seed=1, proboscis=True) as body:
        body.advance(0.2, (0.0, 0.0))
        rest = body.labellum_tip_mm().copy()
        rest_clearance = body.labellar_ground_clearance_mm()
        body.set_proboscis(1.0)
        body.advance(0.3, (0.0, 0.0))
        out = body.labellum_tip_mm().copy()
        assert max(body.labellar_ground_clearance_mm()) < min(rest_clearance) - 0.20
        assert out[2] < rest[2] - 0.25  # tip drops by a few tenths of a mm
        assert out[0] > rest[0] + 0.05  # and moves forward
        assert abs(out[1] - rest[1]) < 0.05
        body.set_proboscis(0.0)
        body.advance(0.4, (0.0, 0.0))
        assert np.linalg.norm(body.labellum_tip_mm() - rest) < 0.08
        assert body.observe().upright_cosine > 0.9  # the mouthpart does not tip the fly
        with pytest.raises(ValueError):
            body.set_proboscis(float("nan"))


@pytest.mark.integration
def test_labellar_bristle_clearance_reflects_with_the_mouth_pose():
    from fly_reembodiment.physics import FlyGymBody

    with FlyGymBody(seed=1, proboscis=True, anatomical_hinge=True) as body:
        rotation = body.sim.mj_data.xmat[body._haustellum_body]
        sine, cosine = 0.5, np.sqrt(0.75)
        rotation[:] = [1, 0, 0, 0, cosine, -sine, 0, sine, cosine]
        rolled_left = body.labellar_ground_clearance_mm(reach_mm=0.025)
        rotation[:] = [1, 0, 0, 0, cosine, sine, 0, -sine, cosine]
        rolled_right = body.labellar_ground_clearance_mm(reach_mm=0.025)
        assert rolled_left[0] > rolled_left[1]
        assert rolled_left == pytest.approx(rolled_right[::-1], abs=1e-8)


@pytest.mark.integration
def test_native_mn7_spikes_open_the_ipsilateral_labellar_hinge():
    from fly_reembodiment.physics import FlyGymBody

    readout = pb.LabellarAbductionReadout((("left",), ("right",)))
    with FlyGymBody(seed=1, proboscis=True, anatomical_hinge=True, labellar_abduction=True) as body:
        body.advance(0.12, (0.0, 0.0))
        resting_aperture = np.linalg.norm(np.diff(body.labellar_pose()["inner_surface_mm"], axis=0))
        assert resting_aperture < 0.005
        for step in range(16):
            spikes = {"left": 2} if step < 8 else {}
            signals = readout.read({}, ReadoutContext(step * 0.02, 0.02, False, spikes))
            body.set_labellar_abduction(signals["labellar_abduction"])
            body.advance(0.02, (0.0, 0.0))
            if step == 7:
                pose = body.labellar_pose()
                left, right = pose["angles_rad"]
                assert left > 0.35 and abs(right) < 0.04
                assert np.linalg.norm(np.diff(pose["inner_surface_mm"], axis=0)) > resting_aperture + 0.02
                surfaces = body.labellar_contact_geometry()
                heights = [lobe["center_mm"][2] - np.linalg.norm(lobe["axes_mm"][2]) for lobe in surfaces]
                assert heights == pytest.approx(body.labellar_ground_clearance_mm())
        returned = body.labellar_pose()
        assert all(abs(angle) < 0.04 for angle in returned["angles_rad"])
        assert np.linalg.norm(np.diff(returned["inner_surface_mm"], axis=0)) < 0.005


@pytest.mark.integration
def test_articulated_labella_partition_the_original_mouth_inertia():
    import mujoco

    from fly_reembodiment.physics import FlyGymBody

    def composite(body, names):
        model, data = body.sim.mj_model, body.sim.mj_data
        parent = model.body("fly/c_haustellum").id
        local = data.xmat[parent].reshape(3, 3).T
        mass = 0.0
        moment = np.zeros(3)
        inertia = np.zeros((3, 3))
        for name in names:
            index = model.body(f"fly/{name}").id
            part_mass = model.body_mass[index]
            offset = local @ (data.xipos[index] - data.xpos[parent])
            frame = local @ data.ximat[index].reshape(3, 3)
            mass += part_mass
            moment += part_mass * offset
            inertia += (frame * model.body_inertia[index]) @ frame.T
            inertia += part_mass * ((offset @ offset) * np.eye(3) - np.outer(offset, offset))
        return mass, moment, inertia

    with FlyGymBody(proboscis=True, anatomical_hinge=True) as body:
        stock = composite(body, ("c_haustellum",))
    with FlyGymBody(
        proboscis=True, anatomical_hinge=True, labellar_abduction=True, labellar_inertial_partition=True,
    ) as body:
        model, data = body.sim.mj_model, body.sim.mj_data
        for name in pb.LABELLAR_LOBES:
            data.qpos[model.joint(f"fly/{name}_hinge").qposadr[0]] = 0.0
        mujoco.mj_forward(model, data)
        partitioned = composite(body, ("c_haustellum", *pb.LABELLAR_LOBES))
        for observed, expected in zip(partitioned, stock, strict=True):
            np.testing.assert_allclose(observed, expected, rtol=1e-11, atol=1e-18)
        body.advance(0.12, (0.0, 0.0))
        body.set_labellar_abduction((0.65, 0.0))
        body.advance(0.04, (0.0, 0.0))
        left, right = body.labellar_pose()["angles_rad"]
        assert left > 0.1 and left > abs(right)
        assert data.ctrl[model.actuator("fly/labellar_right_motor").id] == 0.0


@pytest.mark.integration
def test_labellar_floor_contact_uses_the_haustellum_geom():
    import mujoco

    from fly_reembodiment.physics import FlyGymBody

    with FlyGymBody(
        seed=1, proboscis=True, head_aim=True, anatomical_hinge=True, labellar_floor_contact=True
    ) as body:
        model, data = body.sim.mj_model, body.sim.mj_data
        ground = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "ground_plane")
        mouth = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "fly/c_haustellum")
        free = int(np.flatnonzero(model.jnt_type == mujoco.mjtJoint.mjJNT_FREE)[0])
        z = model.jnt_qposadr[free] + 2
        data.qpos[z] -= min(body.labellar_ground_clearance_mm()) + 0.02
        mujoco.mj_forward(model, data)
        assert any(
            {contact.geom1, contact.geom2} == {ground, mouth} for contact in data.contact
        )


@pytest.mark.integration
def test_segments_stay_joined():
    """Rostrum and haustellum meshes keep a broad contact over the whole swing (no floating
    labellum): many haustellum vertices lie within 0.02 model units of the rostrum mesh at
    every extension, and none of the stock haustellum geometry moved at rest."""
    import mujoco
    from scipy.spatial import cKDTree

    from fly_reembodiment.physics import FlyGymBody

    with FlyGymBody(seed=1, proboscis=True) as body:
        m, d = body.sim.mj_model, body.sim.mj_data
        bid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "fly/" + n)
        jid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "fly/" + n)
        qr = m.jnt_qposadr[jid(pb.PROBOSCIS_JOINTS[0])]
        qh = m.jnt_qposadr[jid(pb.PROBOSCIS_JOINTS[1])]

        def verts(body_id):
            out = []
            for g in range(m.ngeom):
                if m.geom_bodyid[g] == body_id and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH:
                    mid = m.geom_dataid[g]
                    a, n = m.mesh_vertadr[mid], m.mesh_vertnum[mid]
                    out.append(
                        d.geom_xpos[g] + m.mesh_vert[a : a + n] @ d.geom_xmat[g].reshape(3, 3).T
                    )
            return np.vstack(out)

        for e in (0.0, 0.25, 0.5, 0.75, 1.0):
            d.qpos[qr], d.qpos[qh] = pb.proboscis_targets(e)
            mujoco.mj_forward(m, d)
            dist, _ = cKDTree(verts(bid("c_rostrum"))).query(verts(bid("c_haustellum")))
            assert dist.min() < 0.01
            assert (dist < 0.02).sum() >= 150, e


@pytest.mark.integration
def test_body_without_proboscis_is_unchanged_and_refuses_commands():
    from fly_reembodiment.physics import FlyGymBody

    with FlyGymBody(seed=1) as body:
        assert not body.proboscis
        with pytest.raises(RuntimeError):
            body.set_proboscis(0.5)
        with pytest.raises(RuntimeError):
            body.labellum_tip_mm()


def test_leg_mouth_aim_turns_head_then_mouth_toward_the_touched_spot():
    import math

    aim = pb.LegMouthAim(hold_s=0.5)
    head = (0.0, 0.0)
    aim.feel(0.0, {"lf": (1.0, 0.05)}, "sugar", head, 0.0)  # slightly left: head alone
    assert aim.active and aim.head_yaw == pytest.approx(math.atan2(0.05, 1.0))
    assert aim.mouth_yaw == pytest.approx(0.0)
    aim.feel(0.02, {"lm": (0.0, 1.0), "lf": (0.5, 0.5)}, "sugar", head, 0.0)  # nearest foot
    assert aim.head_yaw == pytest.approx(0.2) and aim.mouth_yaw == pytest.approx(0.0873)
    assert aim.angles() == (aim.head_yaw, 0.0, aim.mouth_yaw)
    aim.feel(0.04, {"rf": (1.0, -1.0)}, "sugar", head, math.pi / 2)  # far right of the heading
    assert aim.head_yaw == pytest.approx(-0.2) and aim.mouth_yaw == pytest.approx(-0.0873)
    aim.feel(0.30, {}, "sugar", head, 0.0)  # held after the foot leaves
    assert aim.active
    aim.feel(0.60, {}, "sugar", head, 0.0)
    assert not aim.active and aim.angles() == (0.0, 0.0, 0.0)
    aim.feel(0.62, {"lf": (1.0, 0.5)}, "bitter", head, 0.0)  # only sugar starts it
    assert not aim.active
    assert aim.provenance.kind == "stand-in"
    assert pb.make_mouth_aim({}) is None
    assert pb.make_mouth_aim({"proboscis_head_aim": {"hold_s": 0.3}}).hold_s == 0.3
    with pytest.raises(ValueError, match="unknown"):
        pb.make_mouth_aim({"proboscis_head_aim": {"hold_s": 0.3, "gain": 1}})


@pytest.mark.integration
def test_head_aim_turns_the_mouth_to_the_commanded_side():
    """Head yaw +0.2 rad (left) moves the labellum tip to the fly's left, within the flybody
    range; commands outside the range are clipped; a body without head aim refuses."""
    from fly_reembodiment.physics import FlyGymBody

    with FlyGymBody(seed=1, proboscis=True, head_aim=True) as body:
        for _ in range(10):
            body.advance(0.02, (0.0, 0.0))
        before = body.labellum_tip_mm()
        body.set_aim(5.0, 0.0, 0.0)  # clipped to 0.2
        for _ in range(25):
            body.advance(0.02, (0.0, 0.0))
        after = body.labellum_tip_mm()
        assert body._aim["c_thorax-c_head-yaw"] == pytest.approx(0.2)
        assert after[1] - before[1] > 0.05  # heading +x at the start: left = +y
        assert body.observe().upright_cosine > 0.95
    with FlyGymBody(seed=1, proboscis=True) as body, pytest.raises(RuntimeError):
        body.set_aim(0.1, 0.0, 0.0)


@pytest.mark.integration
def test_anatomical_hinge_reaches_like_flybody_and_draws_a_membrane():
    """With the hinge at its stock place the fully extended mouth ends about 0.9 mm below the
    head centre (flybody: 0.92 mm), farther than with the shifted hinge, and the drawn joint
    membrane has no mass and no collisions."""
    import mujoco

    from fly_reembodiment.physics import FlyGymBody

    drops = {}
    for anatomical in (False, True):
        with FlyGymBody(seed=1, proboscis=True, anatomical_hinge=anatomical) as body:
            body.advance(0.3, (0.0, 0.0))
            body.set_proboscis(1.0)
            body.advance(0.4, (0.0, 0.0))
            drops[anatomical] = body.head_centre_mm()[2] - body.labellum_tip_mm()[2]
            m = body.sim.mj_model
            g = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "fly/c_haustellum_joint_membrane")
            assert (g >= 0) == anatomical
            if anatomical:
                assert m.geom_contype[g] == 0 and m.geom_conaffinity[g] == 0
    assert drops[True] > 0.85 and drops[True] > drops[False] + 0.1


@pytest.mark.integration
def test_lowering_brings_the_extended_mouth_to_the_floor_and_back():
    """Owner decision 2026-11-30: a fly stopped on sugar lowers its body. Every tibia flexed by
    0.15 rad lowers the head to about 0.9 mm and the fully extended anatomical proboscis then
    reaches the floor; releasing raises the body again; the fly stays upright."""
    from fly_reembodiment.physics import FlyGymBody

    with FlyGymBody(seed=1, proboscis=True, anatomical_hinge=True) as body:
        body.set_proboscis(1.0)
        body.advance(0.6, (0.0, 0.0))
        up = body.head_centre_mm()[2]
        body.set_lowering(1.0, -0.15)
        body.advance(0.8, (0.0, 0.0))
        low, tip = body.head_centre_mm()[2], body.labellum_tip_mm()[2]
        assert up - low > 0.1 and 0.85 < low < 0.97
        assert tip <= 0.06
        assert body.observe().upright_cosine > 0.99
        body.set_lowering(0.0, -0.15)
        body.advance(1.0, (0.43, 0.43))  # walks on: the stance is rebuilt step by step
        after = body.head_centre_mm()[2]
    with FlyGymBody(seed=1, proboscis=True, anatomical_hinge=True) as plain:
        plain.set_proboscis(1.0)
        plain.advance(0.6, (0.0, 0.0))
        plain.advance(0.8, (0.0, 0.0))
        plain.advance(1.0, (0.43, 0.43))
        assert abs(after - plain.head_centre_mm()[2]) < 0.05
