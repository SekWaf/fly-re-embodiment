"""A movable proboscis for the FlyGym body, driven by the brain's proboscis motor neurons.

Opt-in (config ``proboscis = true``); off by default so earlier runs replay identically.

Body (``make_proboscis_fly``): the stock legs-only FlyGym fly plus two hinge joints, head ->
rostrum and rostrum -> haustellum (pitch), with position actuators. The body segments already
exist in FlyGym's NeuroMechFly model (``c_rostrum``, ``c_haustellum``); only the joints are new.

Measured anatomy used (flybody model, ``flygym/assets/model/flybody/{fruitfly.xml,joints.yaml}``,
read verbatim; flybody = Vaxenburg et al., Nature (year and micro-CT basis UNVERIFIED, from memory)):
  * ``rostrum`` hinge: range -1.24 .. 0.183 rad; ``haustellum`` hinge: range -1.59 .. 0.7 rad;
    both with a spring pulling to the retracted pose (``springref`` 0.8, outside the range, so
    the rest pose is the retracted end) -- the spring return is why no retraction motor neuron
    is needed in the model.
  * Extension swing used here: the rostrum swings 1.24 rad and the haustellum 1.59 rad from the
    retracted pose (the sizes of the extension sides of those ranges). The flybody hinge axes are
    in flybody's own frames, so only the sizes carry over; the SIGNS were found in the FlyGym
    model by sweeping the joints and checking that the labellum tip swings forward and down to
    the ground (rostrum -, haustellum +; see tests). Result with the hinge fix below: the tip
    drops about 0.28 mm and moves about 0.13 mm forward (before the hinge was moved into the
    mesh overlap: 0.44 mm and 0.20 mm).
  * FlyGym's neuromechfly joints have no ranges, so the ranges below are enforced by clipping the
    command (the position servo cannot reach outside them).

Motor neurons: McKellar et al. 2020 eLife 9:e54978 (read from a summary only: UNVERIFIED in
detail) name mn9 (muscle 9, rostrum protractor; haustellum extension on activation), mn4 (muscle
4, haustellum extensor), mn1 (muscle 1, rostrum retractor), mn2D/V (accessory retractors), mn3
(haustellum flexor), mn6 (labellar extensor), mn7 (labellar abductor). The FlyWire annotation of
v783 lists 24 ``proboscis_motor_neuron`` cells by cell type (CB0720, CB0762, ...) and does not
say which muscle each one drives, and no CB-type -> mn-name table was found, so the model cannot
tell protractors from retractors: all 24 together drive ONE extension channel (UNVERIFIED
simplification), and retraction is the spring.

Hand-set (no measurement found): the muscle low-pass time constants and the spike rate that
gives full extension. See ``ProboscisReadout``.
"""

import math
from dataclasses import dataclass, field

import numpy as np

from .pipeline import Provenance

# Extension swing sizes (rad), from the flybody joint ranges (see module docstring).
ROSTRUM_SWING_RAD = 1.24  # flybody rostrum range lower limit, -1.24
HAUSTELLUM_SWING_RAD = 1.59  # flybody haustellum range lower limit, -1.59
# Direction of extension in FlyGym's neuromechfly frames (found by geometry, not from flybody).
ROSTRUM_SIGN = -1.0
HAUSTELLUM_SIGN = +1.0

PROBOSCIS_JOINTS = ("c_head-c_rostrum-pitch", "c_rostrum-c_haustellum-pitch")
LABELLAR_LOBES = ("labellar_left", "labellar_right")
LABELLAR_SPREAD_RAD = 0.55  # development travel, pending quantitative abduction measurements

# Head and mouth aim (opt-in ``head_aim``): a fly that tastes sugar with a leg aims the proboscis
# at the touched spot and moves its head toward the sugar (McKellar et al. 2020 eLife 9:e54978,
# Methods, Fig 2H-M; measured in the vertical plane only). Joint ranges from the flybody model
# (``flygym/assets/model/flybody/joints.yaml``, read 2026-11-29): head yaw -0.2..0.2 rad, head
# pitch -0.5..0.3 rad, haustellum yaw -0.0873..0.0873 rad. The directions in FlyGym's frames are
# found by geometry (tests/test_proboscis.py), as for the extension.
HEAD_AIM_JOINTS = ("c_thorax-c_head-yaw", "c_thorax-c_head-pitch", "c_rostrum-c_haustellum-yaw")
AIM_RANGES = {
    "c_thorax-c_head-yaw": (-0.2, 0.2),
    "c_thorax-c_head-pitch": (-0.5, 0.3),
    "c_rostrum-c_haustellum-yaw": (-0.0873, 0.0873),
}


# The haustellum hinge. The stock body origin of the haustellum sits at the far corner of the
# rostrum mesh, where the two meshes only touch at a point; swinging the haustellum 1.6 rad about
# that point opens a visible gap (the labellum looked detached). The hinge is moved this far
# (model units, along the rostrum/haustellum shared +x, towards the head) to a point inside the
# overlap of the two meshes, where they stay in contact over the whole swing (found by sweeping
# candidate pivots; see tests/test_proboscis.py::test_segments_stay_joined). The meshes do not
# move at rest: only the pivot does.
HAUSTELLUM_HINGE_SHIFT = (0.125, 0.0, 0.0)
# Anatomical hinge (opt-in ``anatomical_hinge``, 2026-11-30): the haustellum turns about its stock
# origin, where FlyGym's mesh put it. The shift above shortened the rostrum's lever from 0.372 to
# 0.247 mm and the fully extended mouth then ended 0.74 mm below the head centre, 0.34 mm above the
# floor of a standing fly. At the stock origin the rostrum lever is 0.372 mm, as in the published
# flybody model (0.377 mm, scripts/flybody_proboscis_reach.py), and the extended mouth ends 0.89 mm
# below the head centre (flybody 0.92 mm). The meshes then open at the joint when extended (a real
# proboscis has a membrane there), so a small sphere in the proboscis colour is drawn at the hinge:
# drawing only (no mass, no collisions), it does not move the tip.
JOINT_MEMBRANE_RADIUS = 0.055


def _move_haustellum_hinge(fly) -> None:
    """Move the haustellum body origin (the hinge) by HAUSTELLUM_HINGE_SHIFT and shift its
    geoms and child bodies back, so the rest pose is unchanged."""
    spec = fly.mjcf_root
    body = spec.body("c_haustellum")
    shift = np.asarray(HAUSTELLUM_HINGE_SHIFT, dtype=float)
    body.pos = np.asarray(body.pos, dtype=float) + shift
    for geom in body.geoms:
        geom.pos = np.asarray(geom.pos, dtype=float) - shift
    for child in body.bodies:
        child.pos = np.asarray(child.pos, dtype=float) - shift
    for site in body.sites:
        site.pos = np.asarray(site.pos, dtype=float) - shift
    for cam in body.cameras:
        cam.pos = np.asarray(cam.pos, dtype=float) - shift


def make_proboscis_fly(
    name: str = "fly", colorize: bool = True, head_aim: bool = False, anatomical_hinge: bool = False,
    labellar_abduction: bool = False,
):
    """FlyGym's legs-only locomotion fly plus the two proboscis joints and their actuators;
    ``head_aim`` also frees the head (yaw, pitch) and the haustellum's sideways swing;
    ``anatomical_hinge`` keeps the haustellum hinge at its stock place (see above).
    ``labellar_abduction`` mounts the paired labellar hinges."""
    from flygym.anatomy import (
        PASSIVE_TARSAL_LINKS,
        ActuatedDOFPreset,
        AnatomicalJoint,
        AxesSet,
        AxisOrder,
        JointPreset,
        Skeleton,
    )
    from flygym.compose import ActuatorType, KinematicPosePreset, NeuroMechFly

    neutral = KinematicPosePreset.NEUTRAL.get_pose_by_axis_order(AxisOrder.YAW_PITCH_ROLL)
    legs = Skeleton(axis_order=AxisOrder.YAW_PITCH_ROLL, joint_preset=JointPreset.LEGS_ONLY)
    joints = [
        *legs.anatomical_joints,
        # without head_aim the head stays rigid on the thorax
        AnatomicalJoint("c_thorax", "c_head", AxesSet(["yaw", "pitch"] if head_aim else [])),
        AnatomicalJoint("c_head", "c_rostrum", AxesSet(["pitch"])),
        AnatomicalJoint(
            "c_rostrum", "c_haustellum", AxesSet(["pitch", "yaw"] if head_aim else ["pitch"])
        ),
    ]
    skeleton = Skeleton(axis_order=AxisOrder.YAW_PITCH_ROLL, anatomical_joints=joints)
    fly = NeuroMechFly(name=name)
    made = fly.add_joints(skeleton, neutral_pose=neutral, stiffness=0.05, damping=0.06)
    for dof, joint in made.items():
        if dof.child.link in PASSIVE_TARSAL_LINKS:
            joint.stiffness[0] = 7.5
            joint.damping[0] = 1e-2
    fly.add_actuators(
        skeleton.get_actuated_dofs_from_preset(ActuatedDOFPreset.LEGS_ACTIVE_ONLY),
        ActuatorType.POSITION,
        neutral_input=neutral,
        kp=45.0,
        forcerange=(-65.0, 65.0),
    )
    if labellar_abduction:
        _add_labellar_lobes(fly)
    if not anatomical_hinge:
        _move_haustellum_hinge(fly)
    proboscis = [d for d in made if d.name in PROBOSCIS_JOINTS]
    # Hand-set servo strength: gentle (the proboscis is tiny and light); not measured.
    fly.add_actuators(proboscis, ActuatorType.POSITION, kp=0.5, forcerange=(-5.0, 5.0))
    if head_aim:
        aim = [d for d in made if d.name in HEAD_AIM_JOINTS]
        if len(aim) != len(HEAD_AIM_JOINTS):
            raise RuntimeError(f"head aim joints missing: {[d.name for d in aim]}")
        # Hand-set servo strength (the head is heavier than the proboscis); not measured.
        fly.add_actuators(aim, ActuatorType.POSITION, kp=5.0, forcerange=(-20.0, 20.0))
    fly.add_leg_adhesion(gain=40.0)
    if colorize:
        fly.colorize()
    if anatomical_hinge:
        _add_joint_membrane(fly)
    return fly


def _add_labellar_lobes(fly) -> None:
    """Mount a pair of independently actuated lobes on the distal haustellum."""
    import mujoco

    spec = fly.mjcf_root
    mouth = spec.body("c_haustellum")
    # Ellipsoids approximate the distal mesh envelope in the bundled FlyGym model.
    for name, side in zip(LABELLAR_LOBES, (1.0, -1.0), strict=True):
        lobe = mouth.add_body(name=name, pos=(0.24, side * 0.055, -0.115))
        joint = lobe.add_joint(
            name=f"{name}_hinge", type=mujoco.mjtJoint.mjJNT_HINGE, axis=(0.0, 0.0, side),
            limited=True, range=(0.0, LABELLAR_SPREAD_RAD), stiffness=0.0001,
            solref_limit=(0.001, 1.0),
        )
        lobe.add_geom(
            name=name, type=mujoco.mjtGeom.mjGEOM_ELLIPSOID,
            size=(0.064, 0.089, 0.039), pos=(0.035, side * 0.034, -0.025),
            mass=0.0000003, contype=0, conaffinity=0, group=2, material=mouth.geoms[0].material,
        )
        # The medial surfaces meet at the centerline in the closed pose.
        lobe.add_site(
            name=f"{name}_inner", pos=(0.035, -side * 0.055, -0.025),
            size=(0.003, 0.003, 0.003), rgba=(0.0, 0.0, 0.0, 0.0),
        )
        motor = spec.add_actuator(
            name=f"{name}_motor", target=joint.name, trntype=mujoco.mjtTrn.mjTRN_JOINT,
            ctrllimited=True, ctrlrange=(0.0, LABELLAR_SPREAD_RAD),
            forcelimited=True, forcerange=(-0.0004, 0.0004),
        )
        motor.set_to_position(kp=0.001, dampratio=1.0)


def partition_labellar_inertia(model, data, fly_name: str) -> None:
    """Transfer the lobe mass from the original mouth mesh to its new joints.

    The stock haustellum already includes the labellar tissue. Preserve its
    closed-pose mass, first moment, and inertia tensor while allowing the
    lobes to move independently. Use the compiled lobe masses, which may be
    greater than their declared geom masses due to the compiler mass floor.
    """
    import mujoco

    def rotation(quaternion):
        matrix = np.empty(9)
        mujoco.mju_quat2Mat(matrix, quaternion)
        return matrix.reshape(3, 3)

    def parallel_axis(offset):
        return (offset @ offset) * np.eye(3) - np.outer(offset, offset)

    parent = model.body(f"{fly_name}/c_haustellum")
    mass = float(parent.mass[0])
    center = parent.ipos.copy()
    axes = rotation(parent.iquat)
    residual_mass = mass
    residual_moment = mass * center
    residual_tensor = (axes * parent.inertia) @ axes.T + mass * parallel_axis(center)
    for name in LABELLAR_LOBES:
        lobe = model.body(f"{fly_name}/{name}")
        geom = model.geom(f"{fly_name}/{name}")
        lobe_mass = float(lobe.mass[0])
        frame = rotation(lobe.quat)
        center = lobe.pos + frame @ lobe.ipos
        radii_squared = geom.size**2
        lobe.inertia[:] = lobe_mass / 5.0 * (radii_squared.sum() - radii_squared)
        axes = frame @ rotation(lobe.iquat)
        residual_mass -= lobe_mass
        residual_moment -= lobe_mass * center
        residual_tensor -= (axes * lobe.inertia) @ axes.T + lobe_mass * parallel_axis(center)

    if residual_mass <= 0:
        raise ValueError("Labellar lobes exceed the original mouth mass")
    center = residual_moment / residual_mass
    moments, axes = np.linalg.eigh(residual_tensor - residual_mass * parallel_axis(center))
    if moments[0] <= 0 or moments[2] > moments[0] + moments[1]:
        raise ValueError("Labellar lobes leave an invalid residual mouth inertia")
    if np.linalg.det(axes) < 0:
        axes[:, 0] *= -1
    parent.mass[0] = residual_mass
    parent.ipos[:] = center
    parent.inertia[:] = moments
    mujoco.mju_mat2Quat(parent.iquat, np.ascontiguousarray(axes.ravel()))
    mujoco.mj_setConst(model, data)


def _add_joint_membrane(fly) -> None:
    """A drawn-only sphere at the haustellum hinge, in the proboscis' own material."""
    import mujoco

    body = fly.mjcf_root.body("c_haustellum")
    mesh = next(g for g in body.geoms if g.type == mujoco.mjtGeom.mjGEOM_MESH)
    g = body.add_geom()
    g.name = "c_haustellum_joint_membrane"
    g.type = mujoco.mjtGeom.mjGEOM_SPHERE
    g.size = [JOINT_MEMBRANE_RADIUS, 0.0, 0.0]
    g.pos = [0.0, 0.0, 0.0]
    g.contype, g.conaffinity = 0, 0
    g.mass, g.density = 0.0, 0.0
    g.material = mesh.material
    g.rgba = mesh.rgba


def proboscis_targets(extension: float) -> np.ndarray:
    """Joint targets (rostrum, haustellum), rad, for extension 0 (retracted) .. 1 (full)."""
    e = min(1.0, max(0.0, float(extension)))
    return np.array(
        [ROSTRUM_SIGN * ROSTRUM_SWING_RAD * e, HAUSTELLUM_SIGN * HAUSTELLUM_SWING_RAD * e]
    )


def geom_centre_local(mj_model, geom_name: str) -> tuple[int, np.ndarray]:
    """(body id, centre) of a mesh geom: the middle of its vertices' bounding box, in the frame
    of the body that carries it (MuJoCo merges a rigidly attached segment, such as the head
    without head aim, into its parent body)."""
    import mujoco

    g = mujoco.mj_name2id(mj_model, mujoco.mjtObj.mjOBJ_GEOM, geom_name)
    if g < 0 or mj_model.geom_type[g] != mujoco.mjtGeom.mjGEOM_MESH:
        raise RuntimeError(f"mesh geom {geom_name!r} not found")
    mid = mj_model.geom_dataid[g]
    a, n = mj_model.mesh_vertadr[mid], mj_model.mesh_vertnum[mid]
    rot = np.zeros(9)
    mujoco.mju_quat2Mat(rot, mj_model.geom_quat[g])
    v = mj_model.geom_pos[g] + mj_model.mesh_vert[a : a + n] @ rot.reshape(3, 3).T
    return int(mj_model.geom_bodyid[g]), (v.min(axis=0) + v.max(axis=0)) / 2


def distal_labellum_surface_local(
    mj_model,
    haustellum_body_id: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Distal haustellum vertices and outward normals in the haustellum body frame."""
    import mujoco

    pts, normals = [], []
    for g in range(mj_model.ngeom):
        if mj_model.geom_bodyid[g] != haustellum_body_id:
            continue
        if mj_model.geom_type[g] != mujoco.mjtGeom.mjGEOM_MESH:
            continue
        mid = mj_model.geom_dataid[g]
        a, n = mj_model.mesh_vertadr[mid], mj_model.mesh_vertnum[mid]
        vertices = mj_model.mesh_vert[a : a + n]
        first, count = mj_model.mesh_faceadr[mid], mj_model.mesh_facenum[mid]
        faces = mj_model.mesh_face[first : first + count]
        triangles = vertices[faces]
        face_normals = np.cross(
            triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
        )
        local_normals = np.zeros_like(vertices)
        for column in faces.T:
            np.add.at(local_normals, column, face_normals)
        lengths = np.linalg.norm(local_normals, axis=1, keepdims=True)
        local_normals /= np.maximum(lengths, 1e-12)
        rot = np.zeros(9)
        mujoco.mju_quat2Mat(rot, mj_model.geom_quat[g])
        rotation = rot.reshape(3, 3)
        pts.append(mj_model.geom_pos[g] + vertices @ rotation.T)
        normals.append(local_normals @ rotation.T)
    if not pts:
        raise RuntimeError("haustellum mesh not found")
    v = np.vstack(pts)
    distal = v[:, 0] > v[:, 0].max() - 0.03
    return v[distal], np.vstack(normals)[distal]


def labellum_tip_local(mj_model, haustellum_body_id: int) -> np.ndarray:
    """The labellum tip in the haustellum body frame, averaged over its distal vertices."""
    vertices, _ = distal_labellum_surface_local(mj_model, haustellum_body_id)
    return vertices.mean(axis=0)


@dataclass
class LabellarAbductionReadout:
    """Bilateral muscle activation driven by the corresponding native MN7 spikes."""

    ids_by_side: tuple[tuple[str, ...], tuple[str, ...]]
    name: str = "labellar_abduction"
    activation: tuple[float, float] = field(default=(0.0, 0.0), init=False)
    provenance = Provenance(
        "brain", "Ipsilateral MN7 spikes drive the labellar hinges. The 100 Hz full effort, "
        "25 ms activation time constant, joint travel, and reduced lobe shapes are development assumptions.",
        "McKellar et al. 2020, doi:10.7554/eLife.54978, Figure 9 (MN7 abduction)",
    )

    def __post_init__(self):
        left, right = self.ids_by_side
        if not left or not right or len({*left, *right}) != len(left) + len(right):
            raise ValueError("Labellar abduction needs distinct left and right MN7 cells")

    @property
    def readout_ids(self) -> list[str]:
        return [cell for side in self.ids_by_side for cell in side]

    def read(self, _rates, ctx) -> dict:
        blend = -math.expm1(-ctx.dt / 0.025)
        targets = (
            min(1.0, sum(ctx.spike_counts.get(cell, 0) for cell in cells) / (100 * ctx.dt))
            for cells in self.ids_by_side
        )
        self.activation = tuple(
            level + blend * (target - level) for level, target in zip(self.activation, targets, strict=True)
        )
        return {"labellar_abduction": self.activation}

    def row(self) -> dict:
        return {}

    def reset(self) -> None:
        self.activation = (0.0, 0.0)


@dataclass
class ProboscisReadout:
    """Extension of the proboscis from the brain's proboscis motor neurons.

    Total spikes of the motor neurons per second (``rate``) set a target extension
    ``clip(rate / full_rate_hz, 0, 1)``; the extension follows it with a first-order lag
    (``rise_s`` while rising, ``fall_s`` while falling: muscle activation and the spring return).
    Emits ``proboscis`` (0 = retracted, 1 = fully extended) for the body.

    ``full_rate_hz``, ``rise_s`` and ``fall_s`` are HAND-SET: no measured extension timing or
    motor-neuron rate-to-angle curve was found (McKellar et al. 2020 give the angles only in
    figures; UNVERIFIED). Which muscle each of the motor neurons drives is not known to the
    model (see module docstring), so all of them drive one extension channel.
    """

    ids: list
    full_rate_hz: float = 40.0  # = 8 spikes per 0.2 s from all 24 neurons; hand-set
    rise_s: float = 0.15  # hand-set
    fall_s: float = 0.20  # hand-set
    extension: float = 0.0
    rate_hz: float = 0.0
    name: str = "proboscis"
    _smooth: float = field(default=0.0, repr=False)
    smooth_s: float = 0.1  # window over which spike counts become a rate; hand-set
    frozen: bool = False  # control only: the proboscis never moves (tip geometry stays real)
    motor_group: str | None = None

    def __post_init__(self):
        if not self.ids:
            raise ValueError("proboscis readout needs motor neuron IDs")
        for v in (self.full_rate_hz, self.rise_s, self.fall_s, self.smooth_s):
            if not (math.isfinite(v) and v > 0):
                raise ValueError("proboscis constants must be finite and positive")

    @property
    def readout_ids(self) -> list:
        return list(self.ids)

    @property
    def provenance(self) -> Provenance:
        binding = (
            f"{self.motor_group} drive one shared extension channel"
            if self.motor_group
            else "individual muscle identities unresolved; one extension channel"
        )
        return Provenance(
            "brain",
            f"proboscis extension from the {len(self.ids)} proboscis motor neurons' spike rate "
            f"(full at {self.full_rate_hz:g} Hz; lag {self.rise_s:g}/{self.fall_s:g} s: "
            f"hand-set); joint ranges from the flybody model, spring return; {binding}",
            "flybody joints.yaml; McKellar et al. 2020 eLife 9:e54978 (motor neuron names)",
        )

    def read(self, rates, ctx) -> dict:
        counts = getattr(ctx, "spike_counts", None)
        if counts is None:
            counts = ctx.extra.get("spike_counts", {})
        inst = sum(counts.get(i, 0) for i in self.ids) / ctx.dt
        self._smooth += -math.expm1(-ctx.dt / self.smooth_s) * (inst - self._smooth)
        self.rate_hz = self._smooth
        target = 0.0 if self.frozen else min(1.0, self.rate_hz / self.full_rate_hz)
        tau = self.rise_s if target > self.extension else self.fall_s
        self.extension += -math.expm1(-ctx.dt / tau) * (target - self.extension)
        return {"proboscis": self.extension}

    def row(self) -> dict:
        return {"proboscis_extension": round(self.extension, 4)}

    def reset(self) -> None:
        self.extension, self.rate_hz, self._smooth = 0.0, 0.0, 0.0


@dataclass
class NeckPitchReadout:
    """The bilateral CvN7 output shifts the equilibrium of the physical head pitch servo."""

    ids: list
    rate_hz: float = 0.0
    pitch_rad: float = 0.0
    name: str = "neck_pitch"

    def __post_init__(self):
        if len(self.ids) != 2 or len(set(self.ids)) != 2:
            raise ValueError("neck pitch requires the two distinct CvN7 motor neurons")

    @property
    def readout_ids(self) -> list:
        return self.ids

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "brain",
            "CvN7 spike output biases the pitch servo from neutral toward 15 degrees down; "
            "the linear scale saturates at 40 pooled Hz and uses a 0.135 s filter. This is a "
            "one-axis approximation to the measured proprioceptive convergence",
            "Gorko et al. 2024 Nat 628:596, Fig. 1 and Extended Data Fig. 5",
        )

    def read(self, rates, ctx) -> dict:
        instantaneous = sum(ctx.spike_counts.get(cell, 0) for cell in self.ids) / ctx.dt
        self.rate_hz += -math.expm1(-ctx.dt / 0.135) * (instantaneous - self.rate_hz)
        self.pitch_rad = math.radians(15.0) * min(1.0, self.rate_hz / 40.0)
        return self.row()

    def row(self) -> dict:
        return {"neck_pitch_rad": self.pitch_rad}

    def reset(self) -> None:
        self.rate_hz, self.pitch_rad = 0.0, 0.0


@dataclass
class LegProboscisDrive:
    """Stand-in: a foot standing on sugar extends the proboscis (proboscis extension response,
    PER, to sugar on the legs), until ``hold_s`` after the last foot leaves the sugar.

    In the fly, leg sweet neurons drive proboscis extension (Thoma et al. 2016 Nat Commun
    7:10678, from a search summary: UNVERIFIED in detail) through the nerve cord and the
    subesophageal zone. The brain data hold no leg sweet neurons that reach the proboscis motor
    neurons (open-loop screen runs/leg-taste-screen: LgAG -> MN9 = 0 Hz), so the brain cannot do
    this and this stand-in does. ``level`` and ``hold_s`` are hand-made. Only sugar counts
    (bitter and plain food do not start it). The larger of this and the brain's own
    motor-neuron extension is used. Opt-in: ``proboscis_leg_extension = {level, hold_s}``.
    """

    level: float
    hold_s: float
    until: float = -math.inf
    active: bool = False
    name: str = "leg_proboscis_drive"

    def __post_init__(self):
        if not (0.0 < self.level <= 1.0 and math.isfinite(self.hold_s) and self.hold_s >= 0):
            raise ValueError("leg drive level must be in (0, 1] and hold_s finite, nonnegative")

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "stand-in",
            f"a foot on sugar extends the proboscis to {self.level:g} until {self.hold_s:g} s "
            "after the last foot leaves (leg sweet neurons -> proboscis, absent from the brain "
            "data; level and hold hand-made)",
            "Thoma et al. 2016 Nat Commun 7:10678",
        )

    def feel(self, t: float, feet_on: list, what: str) -> None:
        on = bool(feet_on) and what in ("sugar", "both")
        if on:
            self.until = t + self.hold_s
        self.active = on or t < self.until - 1e-9

    def extension(self, brain_extension: float) -> float:
        return max(brain_extension, self.level) if self.active else brain_extension

    def row(self) -> dict:
        return {"leg_proboscis_drive": self.active}

    def reset(self) -> None:
        self.until, self.active = -math.inf, False


@dataclass
class LegMouthAim:
    """Stand-in: a foot standing on sugar turns the head and swings the mouth toward the spot that
    foot touched, until ``hold_s`` after the last foot leaves the sugar; then they return to
    straight ahead.

    Real flies aim the proboscis at the spot where the legs tasted sugar and move the head toward
    it (McKellar et al. 2020 eLife 9:e54978, Methods, Fig 2H-M; tethered flies, measured in the
    vertical plane only, so the sideways aim used here is UNVERIFIED). The path from leg taste
    to the head and mouth muscles runs through the nerve cord, absent from the brain data.
    Angles are limited to the flybody joint ranges (``AIM_RANGES``): the head turns first, the
    mouth takes the rest. The head does not nod (pitch stays 0). ``hold_s`` is hand-made.
    Opt-in: ``proboscis_head_aim = {hold_s}`` (needs ``proboscis = true``).
    """

    hold_s: float
    until: float = -math.inf
    active: bool = False
    target_mm: tuple | None = None
    head_yaw: float = 0.0
    mouth_yaw: float = 0.0
    name: str = "leg_mouth_aim"

    def __post_init__(self):
        if not (math.isfinite(self.hold_s) and self.hold_s >= 0):
            raise ValueError("mouth aim hold_s must be finite and nonnegative")

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "stand-in",
            "a foot on sugar turns the head (up to 0.2 rad) and swings the mouth (up to 0.087 rad) "
            f"toward the touched spot, until {self.hold_s:g} s after the last foot leaves (leg "
            "taste -> head and mouth muscles through the nerve cord, absent from the brain data)",
            "McKellar et al. 2020 eLife 9:e54978; flybody joint ranges",
        )

    def feel(self, t: float, feet_on: dict, what: str, head_mm, heading_rad: float) -> None:
        """``feet_on``: foot name -> (x, y) mm of each foot standing on the food; ``head_mm``:
        the head's (x, y); ``heading_rad``: the body's heading."""
        on = bool(feet_on) and what in ("sugar", "both")
        if on:
            self.until = t + self.hold_s
            self.target_mm = min(
                feet_on.values(), key=lambda p: math.dist(p[:2], tuple(head_mm[:2]))
            )[:2]
        self.active = on or t < self.until - 1e-9
        self.head_yaw = self.mouth_yaw = 0.0
        if self.active and self.target_mm is not None:
            dx, dy = self.target_mm[0] - head_mm[0], self.target_mm[1] - head_mm[1]
            bearing = math.remainder(math.atan2(dy, dx) - heading_rad, math.tau)
            low, high = AIM_RANGES["c_thorax-c_head-yaw"]
            self.head_yaw = min(high, max(low, bearing))
            low, high = AIM_RANGES["c_rostrum-c_haustellum-yaw"]
            self.mouth_yaw = min(high, max(low, bearing - self.head_yaw))

    def angles(self) -> tuple[float, float, float]:
        """(head yaw, head pitch, mouth yaw) for ``FlyGymBody.set_aim``; positive = left."""
        return (self.head_yaw, 0.0, self.mouth_yaw)

    def row(self) -> dict:
        return {
            "mouth_aim": self.active,
            "head_yaw": round(self.head_yaw, 4),
            "mouth_yaw": round(self.mouth_yaw, 4),
        }

    def reset(self) -> None:
        self.until, self.active, self.target_mm = -math.inf, False, None
        self.head_yaw = self.mouth_yaw = 0.0


def make_mouth_aim(config: dict):
    """``proboscis_head_aim = {hold_s}`` -> LegMouthAim, else None."""
    spec = config.get("proboscis_head_aim")
    if not spec:
        return None
    unknown = set(spec) - {"hold_s"}
    if unknown:
        raise ValueError(f"proboscis_head_aim: unknown keys {sorted(unknown)}")
    return LegMouthAim(float(spec["hold_s"]))


def make_leg_drive(config: dict):
    """``proboscis_leg_extension = {level, hold_s}`` -> LegProboscisDrive, else None."""
    spec = config.get("proboscis_leg_extension")
    if not spec:
        return None
    unknown = set(spec) - {"level", "hold_s"}
    if unknown:
        raise ValueError(f"proboscis_leg_extension: unknown keys {sorted(unknown)}")
    return LegProboscisDrive(float(spec["level"]), float(spec["hold_s"]))
