"""FlyGym 2.x adapter using the released hybrid controller, not a learned policy."""

import math
import os
import sys
from functools import partial
from pathlib import Path

import numpy as np

from .interfaces import MotorCommand, Observation

FEET = ("lf", "lm", "lh", "rf", "rm", "rh")  # left/right front, middle, hind legs
LABELLAR_FLOOR_CONTACT_MASK = 1 << 18


# Index of each leg's femur-tibia pitch in the 42 leg joint angles (7 per leg: coxa yaw, pitch,
# roll; trochanter-femur pitch, roll; femur-tibia pitch; tibia-tarsus pitch; FlyGym leg order).
TIBIA_PITCH_INDEX = [leg * 7 + 5 for leg in range(6)]


class FlyGymBody:
    def __init__(
        self,
        *,
        seed: int = 0,
        render: bool = False,
        vision: bool = False,
        food_marks: list[tuple[float, float, float]] | None = None,
        proboscis: bool = False,
        head_aim: bool = False,
        anatomical_hinge: bool = False,
        spawn_yaw_deg: float = 0.0,
        reflected_stride_curves: dict | None = None,
        labellar_floor_contact: bool = False,
        labellar_abduction: bool = False,
        labellar_inertial_partition: bool = False,
    ):
        """``vision`` adds FlyGym's compound eyes; ``food_marks`` adds (x, y, radius_mm)
        yellow food blobs that only the eyes render (geom group 3, no collisions).
        ``proboscis`` adds the two movable proboscis joints (see proboscis.py); ``head_aim``
        (needs ``proboscis``) also lets the head turn and nod and the mouth swing sideways;
        ``anatomical_hinge`` (needs ``proboscis``) keeps the haustellum hinge where the anatomy
        puts it (proboscis.py). ``reflected_stride_curves`` gives reverse steps their own
        foot path while keeping gait phase advancing forward. ``labellar_floor_contact``
        lets the mouth collide with the flat substrate. ``labellar_abduction``
        adds two independent hinges at the distal mouth. The inertial partition
        redistributes the original mouth inertia across those hinges."""
        from flygym import Simulation
        from flygym.anatomy import BodySegment, ContactBodiesPreset
        from flygym.compose import FlatGroundWorld
        from flygym.utils.math import Rotation3D
        from flygym_demo.complex_terrain import (
            HybridTurningController,
            LocomotionAction,
            PreprogrammedSteps,
            make_locomotion_fly,
        )

        if head_aim and not proboscis:
            raise ValueError("head_aim needs proboscis = True")
        if (labellar_floor_contact or labellar_abduction) and not proboscis:
            raise ValueError("Labellar movement and contact require proboscis = True")
        if labellar_inertial_partition and not labellar_abduction:
            raise ValueError("The labellar inertial partition requires moving labella")
        self.proboscis = proboscis
        self.head_aim = head_aim
        self._reflected_stride_curves = reflected_stride_curves
        self._proboscis_extension = 0.0
        self._labellar_control = (0.0, 0.0)
        self._labellar_actuators = None
        self._aim = {}
        # Lowering the body (stand-in, owner decision 2026-11-30): every tibia flexed by
        # ``_lower_rad`` x level; the level follows its target with ``_lower_tau_s``.
        self._lower_target, self._lower_level = 0.0, 0.0
        self._lower_rad, self._lower_tau_s = 0.0, 0.15
        if proboscis:
            from .proboscis import HEAD_AIM_JOINTS, LABELLAR_LOBES, make_proboscis_fly

            self.fly = make_proboscis_fly(
                name="fly", head_aim=head_aim, anatomical_hinge=anatomical_hinge,
                labellar_abduction=labellar_abduction,
            )
            self._aim = dict.fromkeys(HEAD_AIM_JOINTS, 0.0) if head_aim else {}
        else:
            self.fly = make_locomotion_fly(name="fly", add_adhesion=True, colorize=True)
        self._vision = vision
        if vision:
            self.fly.add_vision()
        cam = self.fly.add_tracking_camera(
            name="body_cam",
            pos_offset=(-0.5, -7.5, 0.0),
            rotation=Rotation3D("euler", (1.57, 0.0, 0.0)),
            fovy=35.0,
        )
        world = FlatGroundWorld()
        self._food_names = []
        for index, (x, y, radius) in enumerate(food_marks or []):
            import mujoco

            name = f"food_mark_{index}"
            world.mjcf_root.worldbody.add_geom(
                name=name,
                type=mujoco.mjtGeom.mjGEOM_ELLIPSOID,
                size=[radius, radius, 0.55 * radius],
                pos=[x, y, 0.3 * radius],
                rgba=[0.98, 0.80, 0.22, 0.0],
                contype=0,
                conaffinity=0,
                group=3,
            )
            self._food_names.append(name)
        half_yaw = math.radians(spawn_yaw_deg) / 2
        world.add_fly(
            self.fly,
            [0, 0, 0.8],
            Rotation3D("quat", [math.cos(half_yaw), 0, 0, math.sin(half_yaw)]),
            bodysegs_with_ground_contact=ContactBodiesPreset.TIBIA_TARSUS_ONLY,
            add_ground_contact_sensors=False,
        )
        if labellar_floor_contact:
            from flygym.compose.physics import ContactParams

            # Static-body fusion can reorder the geom IDs stored by an explicit mouth pair.
            # A dedicated mask follows the actual mouth and ground geoms through compilation.
            world.ground_geom.conaffinity |= LABELLAR_FLOOR_CONTACT_MASK
            contact = ContactParams()
            for name in LABELLAR_LOBES if labellar_abduction else ("c_haustellum",):
                mouth = world.mjcf_root.geom(f"{self.fly.name}/{name}")
                mouth.contype |= LABELLAR_FLOOR_CONTACT_MASK
                mouth.priority = 1
                mouth.friction = [
                    contact.sliding_friction,
                    contact.torsional_friction,
                    contact.rolling_friction,
                ]
                mouth.solref = contact.get_solref_tuple()
                mouth.solimp = contact.get_solimp_tuple()
                mouth.margin = contact.margin
        self.sim = Simulation(world)
        import mujoco

        if labellar_inertial_partition:
            from .proboscis import partition_labellar_inertia

            partition_labellar_inertia(self.sim.mj_model, self.sim.mj_data, self.fly.name)
        if labellar_abduction:
            model = self.sim.mj_model
            names = [f"{self.fly.name}/{name}" for name in LABELLAR_LOBES]
            self._labellar_geoms = np.array([model.geom(name).id for name in names])
            self._labellar_sites = np.array([model.site(f"{name}_inner").id for name in names])
            self._labellar_qpos = np.array([model.joint(f"{name}_hinge").qposadr[0] for name in names])
            self._labellar_actuators = np.array([model.actuator(f"{name}_motor").id for name in names])

        self._food_geoms = [
            mujoco.mj_name2id(self.sim.mj_model, mujoco.mjtObj.mjOBJ_GEOM, name)
            for name in self._food_names
        ]
        if any(geom < 0 for geom in self._food_geoms):
            raise RuntimeError("Food mark geoms not found in the compiled model")
        if vision:
            # FlyGym builds this lazily and hides groups 1-2; also show group 3 (food).
            from flygym.vision.retina import Retina

            self.sim.retina = Retina()
            self.sim.eye_renderer = mujoco.Renderer(
                self.sim.mj_model, height=self.sim.retina.nrows, width=self.sim.retina.ncols
            )
            option = mujoco.MjvOption()
            option.geomgroup[1] = 0
            option.geomgroup[2] = 0
            option.geomgroup[3] = 1
            self.sim.eye_renderer_scene_option = option
        self.timestep = self.sim.timestep
        self._steps = 0
        self._render = render
        self._frame_times_s = []
        if render:
            if sys.platform == "win32" and os.environ.get("MUJOCO_GL", "").lower() in {
                "egl",
                "osmesa",
            }:
                raise RuntimeError(
                    "MUJOCO_GL=egl/osmesa is Linux-only; unset MUJOCO_GL on Windows "
                    "(MuJoCo uses WGL there) or pass --no-video"
                )
            self.sim.set_renderer(
                [cam],
                camera_res=(480, 640),
                playback_speed=0.2,
                output_fps=25,
            )
        self.camera_name = cam.name
        steps = PreprogrammedSteps()
        order = self.fly.get_actuated_jointdofs_order("position")
        self._mouth_order = []
        if proboscis:  # the leg controller drives the legs only; the mouth parts are added below
            from .proboscis import HEAD_AIM_JOINTS, PROBOSCIS_JOINTS

            mouth = set(PROBOSCIS_JOINTS) | (set(HEAD_AIM_JOINTS) if head_aim else set())
            is_mouth = [d.name in mouth for d in order]
            if any(is_mouth[: len(order) - sum(is_mouth)]):
                raise RuntimeError("mouth actuators must follow the leg actuators")
            self._mouth_order = [d.name for d in order if d.name in mouth]
            order = [d for d in order if d.name not in mouth]
        self._dof_order = order
        self._neutral = steps.default_pose_by_dof_order(order)
        self._foreleg_indices = [
            i for i, dof in enumerate(order) if dof.child.name.startswith(("lf_", "rf_"))
        ]
        self.controller = HybridTurningController(
            timestep=self.timestep,
            preprogrammed_steps=steps,
            output_dof_order=order,
        )
        self.sim.reset()
        self.controller.reset(seed=seed)
        self._apply(
            LocomotionAction(
                joint_angles=steps.default_pose_by_dof_order(order),
                adhesion_onoff=np.ones(6, dtype=bool),
            )
        )
        self.sim.warmup()
        self._leg_sampler = None
        self._thorax_idx = self.fly.get_bodysegs_order().index(BodySegment("c_thorax"))
        self._antenna_indices = [
            self.fly.get_bodysegs_order().index(BodySegment(s))
            for s in ("l_funiculus", "r_funiculus")
        ]
        import mujoco

        model = self.sim.mj_model
        self._head_frame_body = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, f"{self.fly.name}/c_head")
        if self._head_frame_body < 0:  # The stock model fuses the fixed head to the thorax.
            self._head_frame_body = model.body(f"{self.fly.name}/c_thorax").id
        order = self.fly.get_bodysegs_order()
        self._foot_indices = [  # last tarsal segment of each leg: where the fly touches
            order.index(BodySegment(f"{leg}_tarsus5")) for leg in FEET
        ]
        self._tip_local = None
        if proboscis:
            from .proboscis import distal_labellum_surface_local

            self._haustellum_body = mujoco.mj_name2id(
                self.sim.mj_model, mujoco.mjtObj.mjOBJ_BODY, "fly/c_haustellum"
            )
            distal, normals = distal_labellum_surface_local(
                self.sim.mj_model, self._haustellum_body
            )
            self._tip_local = distal.mean(axis=0)
            lateral_offset = distal[:, 1] - self._tip_local[1]
            # The centerline seam is not an outer bristle surface. Its
            # roundoff-sized lateral offsets must not pick a lobe.
            left, right = lateral_offset > 1e-9, lateral_offset < -1e-9
            self._labellar_halves_local = (
                (distal[left], normals[left]),
                (distal[right], normals[right]),
            )
            from .proboscis import geom_centre_local

            self._head_body, self._head_local = geom_centre_local(self.sim.mj_model, "fly/c_head")

    def _apply(self, action) -> None:
        """Write leg commands (and the proboscis targets, if the body has them) and adhesion."""
        from flygym_demo.complex_terrain import LocomotionAction, apply_locomotion_action

        if self._lower_rad and (self._lower_level or self._lower_target):
            self._lower_level += (self._lower_target - self._lower_level) * min(
                1.0, self.timestep / self._lower_tau_s
            )
            angles = np.array(action.joint_angles, dtype=float)
            angles[TIBIA_PITCH_INDEX] += self._lower_rad * self._lower_level
            action = LocomotionAction(angles, action.adhesion_onoff)

        if self.proboscis:
            from .proboscis import PROBOSCIS_JOINTS, proboscis_targets

            target = dict(
                zip(PROBOSCIS_JOINTS, proboscis_targets(self._proboscis_extension), strict=True)
            )
            target |= self._aim
            mouth = [target[name] for name in self._mouth_order]
            action = LocomotionAction(
                np.concatenate([action.joint_angles, mouth]), action.adhesion_onoff
            )
        apply_locomotion_action(self.sim, self.fly.name, action)
        if self._labellar_actuators is not None:
            self.sim.mj_data.ctrl[self._labellar_actuators] = self._labellar_control

    def set_lowering(self, level: float, tibia_rad: float, tau_s: float = 0.15) -> None:
        """Lower the body: target level 0 (normal) .. 1 (every tibia flexed by ``tibia_rad``,
        negative = more flexed, body lower), reached with time constant ``tau_s``."""
        if not (math.isfinite(level) and math.isfinite(tibia_rad) and tau_s > 0):
            raise ValueError("lowering level, tibia_rad and tau_s must be finite, tau_s > 0")
        self._lower_target = min(1.0, max(0.0, float(level)))
        self._lower_rad, self._lower_tau_s = float(tibia_rad), float(tau_s)

    @property
    def lowering(self) -> float:
        return self._lower_level

    def set_proboscis(self, extension: float) -> None:
        """Command the proboscis: 0 retracted .. 1 fully extended (applied from the next step)."""
        if not self.proboscis:
            raise RuntimeError("Body constructed without a proboscis")
        if not math.isfinite(extension):
            raise ValueError("proboscis extension must be finite")
        self._proboscis_extension = min(1.0, max(0.0, float(extension)))

    def set_labellar_abduction(self, activation: tuple[float, float]) -> None:
        """Apply left and right abductor activation to the mouth hinges."""
        from .proboscis import LABELLAR_SPREAD_RAD

        if self._labellar_actuators is None:
            raise RuntimeError("The body has no labellar hinges")
        left, right = activation
        if not all(math.isfinite(value) and 0.0 <= value <= 1.0 for value in (left, right)):
            raise ValueError("Labellar abductor activation must be in [0, 1]")
        self._labellar_control = left * LABELLAR_SPREAD_RAD, right * LABELLAR_SPREAD_RAD

    def labellar_pose(self) -> dict:
        """Actual joint angles and inner surfaces in world coordinates."""
        if self._labellar_actuators is None:
            raise RuntimeError("The body has no labellar hinges")
        data = self.sim.mj_data
        return {
            "angles_rad": data.qpos[self._labellar_qpos].tolist(),
            "inner_surface_mm": data.site_xpos[self._labellar_sites].tolist(),
        }

    def labellar_inlet_geometry(self) -> dict:
        """World positions of the medial lip surfaces and the mouth's lateral axis."""
        data = self.sim.mj_data
        return {
            "edges_mm": self.labellar_pose()["inner_surface_mm"],
            "lateral_axis": data.xmat[self._haustellum_body].reshape(3, 3)[:, 1].tolist(),
        }

    def labellar_contact_geometry(self) -> list[dict]:
        """World ellipsoids of the two labellar surfaces, in millimeters."""
        if self._labellar_actuators is None:
            raise RuntimeError("The body has no labellar hinges")
        data = self.sim.mj_data
        geoms = self._labellar_geoms
        centers = data.geom_xpos[geoms]
        rotations = data.geom_xmat[geoms].reshape(2, 3, 3)
        sizes = self.sim.mj_model.geom_size[geoms]
        return [
            {"center_mm": center.tolist(), "axes_mm": (rotation * size).tolist()}
            for center, rotation, size in zip(centers, rotations, sizes, strict=True)
        ]

    def set_aim(self, head_yaw: float, head_pitch: float, mouth_yaw: float) -> None:
        """Command the head's turn and nod and the mouth's sideways swing (rad, joint frames;
        clipped to the flybody ranges), applied from the next step. Needs ``head_aim``."""
        if not self.head_aim:
            raise RuntimeError("Body constructed without head aim")
        from .proboscis import AIM_RANGES, HEAD_AIM_JOINTS

        for name, value in zip(HEAD_AIM_JOINTS, (head_yaw, head_pitch, mouth_yaw), strict=True):
            if not math.isfinite(value):
                raise ValueError("aim angles must be finite")
            low, high = AIM_RANGES[name]
            self._aim[name] = min(high, max(low, float(value)))

    @property
    def neck_pitch_command_rad(self) -> float:
        """The applied pitch target for the neck position servo."""
        return self._aim["c_thorax-c_head-pitch"]

    @property
    def proboscis_extension(self) -> float:
        """The commanded proboscis extension, 0 (retracted) .. 1 (full)."""
        return self._proboscis_extension

    def head_centre_mm(self) -> np.ndarray:
        """World position (mm) of the centre of the head capsule's mesh (needs ``proboscis``):
        what an overhead camera tracks as the head (Corrales-Carvajal et al. 2016)."""
        if self._tip_local is None:
            raise RuntimeError("Body constructed without a proboscis")
        d = self.sim.mj_data
        b = self._head_body
        return d.xpos[b] + d.xmat[b].reshape(3, 3) @ self._head_local

    def labellum_tip_mm(self) -> np.ndarray:
        """World position (mm) of the labellum tip (needs ``proboscis=True``)."""
        if self._tip_local is None:
            raise RuntimeError("Body constructed without a proboscis")
        d = self.sim.mj_data
        b = self._haustellum_body
        return d.xpos[b] + d.xmat[b].reshape(3, 3) @ self._tip_local

    def labellar_ground_clearance_mm(self, reach_mm: float = 0.0) -> tuple[float, float]:
        """Left/right clearance from outward extensions of the distal mesh to the flat floor."""
        if self._tip_local is None:
            raise RuntimeError("Body constructed without a proboscis")
        d = self.sim.mj_data
        if self._labellar_actuators is not None:
            vertical = d.geom_xmat[self._labellar_geoms].reshape(2, 3, 3)[:, 2]
            sizes = self.sim.mj_model.geom_size[self._labellar_geoms]
            support = np.linalg.norm(vertical * sizes, axis=1)
            return tuple((d.geom_xpos[self._labellar_geoms, 2] - support - reach_mm).tolist())
        b = self._haustellum_body
        vertical = d.xmat[b].reshape(3, 3)[2]
        z = d.xpos[b, 2]
        return tuple(
            float(z + ((vertices + reach_mm * normals) @ vertical).min())
            for vertices, normals in self._labellar_halves_local
        )

    def observe(self) -> Observation:
        pos = self.sim.get_body_positions(self.fly.name)[self._thorax_idx]
        w, x, y, z = self.sim.get_body_rotations(self.fly.name)[self._thorax_idx]
        return Observation(
            time_s=self._steps * self.timestep,
            position_mm=tuple(float(v) for v in pos),
            yaw_rad=math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)),
            upright_cosine=float(1 - 2 * (x * x + y * y)),
            antenna_left_mm=tuple(
                float(v)
                for v in self.sim.get_body_positions(self.fly.name)[self._antenna_indices[0]]
            ),
            antenna_right_mm=tuple(
                float(v)
                for v in self.sim.get_body_positions(self.fly.name)[self._antenna_indices[1]]
            ),
        )

    def wind_in_head_plane(self, wind_from_rad: float) -> tuple[float, float]:
        """Return the bearing and magnitude of horizontal airflow in the head's XY plane."""
        head_axes = self.sim.mj_data.xmat[self._head_frame_body].reshape(3, 3)
        world_wind = np.array([math.cos(wind_from_rad), math.sin(wind_from_rad)])
        forward, left = world_wind @ head_axes[:2, :2]
        return math.atan2(left, forward), math.hypot(forward, left)

    def feet_mm(self) -> np.ndarray:
        """Positions (6 x 3, mm) of the last tarsal segment of each leg, in FEET order."""
        return np.asarray(self.sim.get_body_positions(self.fly.name)[self._foot_indices], float)

    def show_food(self, index: int | None) -> None:
        """Make only food mark ``index`` visible to the eyes (None hides all)."""
        for i, geom in enumerate(self._food_geoms):
            self.sim.mj_model.geom_rgba[geom, 3] = 1.0 if i == index else 0.0

    def ommatidia(self) -> np.ndarray:
        """Eye readouts, shape (2 eyes: left, right; 721 ommatidia; 2 channels)."""
        if not self._vision:
            raise RuntimeError("Body constructed without vision")
        return self.sim.get_ommatidia_readouts(self.fly.name)

    def foreleg_angles(self) -> tuple[float, ...]:
        # get_joint_angles includes passive tarsi, so resolve active DOFs explicitly.
        all_dofs = self.fly.get_jointdofs_order()
        q = self.sim.get_joint_angles(self.fly.name)
        return tuple(float(q[all_dofs.index(self._dof_order[i])]) for i in self._foreleg_indices)

    def enable_leg_sampling(self) -> None:
        from .leg_feedback import LegSampler

        self._leg_sampler = LegSampler(self)

    def leg_samples(self):
        return self._leg_sampler.samples()

    def advance_command(self, duration_s: float, command: MotorCommand) -> None:
        if command.behavior == "walk":
            self.advance(duration_s, (command.left, command.right))
            return
        if command.behavior not in {"hold", "groom"}:
            raise ValueError(f"Unknown motor primitive: {command.behavior}")
        if not math.isfinite(command.groom_strength) or not 0 <= command.groom_strength <= 1:
            raise ValueError("Grooming activation must be in [0, 1]")
        if not math.isfinite(duration_s) or duration_s <= 0:
            raise ValueError("duration_s must be positive")
        steps = round(duration_s / self.timestep)
        if not math.isclose(steps * self.timestep, duration_s, rel_tol=0, abs_tol=1e-10):
            raise ValueError("duration_s must be an integer multiple of the physics timestep")
        from flygym_demo.complex_terrain import LocomotionAction

        strength = command.groom_strength if command.behavior == "groom" else 0.0
        for _ in range(steps):
            angles = self._neutral.copy()
            phase = 2 * math.pi * 4.0 * self._steps * self.timestep
            # Explicitly hand-designed foreleg exercise. No claim of antenna
            # contact, natural grooming kinematics or recovered VNC motor output.
            for i in self._foreleg_indices:
                dof = self._dof_order[i]
                side_phase = 0 if dof.child.name.startswith("lf_") else math.pi
                wave = math.sin(phase + side_phase)
                if dof.axis.value == "pitch" and dof.child.link == "coxa":
                    angles[i] += strength * (0.45 + 0.15 * wave)
                elif dof.axis.value == "pitch" and dof.child.link == "tibia":
                    angles[i] += strength * (0.2 + 0.25 * wave)
            adhesion = np.ones(6, dtype=bool)
            if strength > 0:
                adhesion[[0, 3]] = False
            self._apply(LocomotionAction(angles, adhesion))
            self.sim.step()
            if self._leg_sampler is not None:
                self._leg_sampler.record_contact()
            self._steps += 1
            if self._render and self.sim.render_as_needed():
                self._frame_times_s.append(self._steps * self.timestep)
        if not np.isfinite(self.sim.mj_data.qpos).all():
            raise RuntimeError("MuJoCo returned nonfinite joint positions")

    def advance(self, duration_s: float, drive: tuple[float, float]) -> None:
        from flygym_demo.complex_terrain import HybridControllerObservation

        drive_array = np.asarray(drive, dtype=float)
        if (
            drive_array.shape != (2,)
            or not np.isfinite(drive_array).all()
            or np.any(np.abs(drive_array) > 1.5)
        ):
            raise ValueError("Bilateral drive must be two finite values in [-1.5, 1.5]")
        if not math.isfinite(duration_s) or duration_s <= 0:
            raise ValueError("duration_s must be finite and positive")
        steps = round(duration_s / self.timestep)
        if not math.isclose(steps * self.timestep, duration_s, rel_tol=0, abs_tol=1e-10):
            raise ValueError("duration_s must be an integer multiple of the physics timestep")
        step = self.controller.step
        if self._reflected_stride_curves is not None:
            from .stride_geometry import reflected_stride_step

            step = partial(reflected_stride_step, self.controller, self._reflected_stride_curves)
        for _ in range(steps):
            obs = HybridControllerObservation.from_sim(self.sim, self.fly.name)
            action = step(drive_array, obs)
            self._apply(action)
            self.sim.step()
            if self._leg_sampler is not None:
                self._leg_sampler.record_contact()
            self._steps += 1
            if self._render and self.sim.render_as_needed():
                self._frame_times_s.append(self._steps * self.timestep)
        state = self.observe()
        if not np.isfinite((*state.position_mm, state.yaw_rad, state.upright_cosine)).all():
            raise RuntimeError("MuJoCo returned nonfinite body state")

    def save_video(self, path: Path, *, rows=None, label="Simulation", readout_labels=None) -> None:
        if not self._render:
            raise RuntimeError("Video requested from body constructed with render=False")
        if rows is None:
            self.sim.renderer.save_video(path)
            return
        import imageio.v2 as imageio
        from PIL import Image, ImageDraw, ImageFont

        frames = self.sim.renderer.frames[self.camera_name]
        font = ImageFont.load_default(size=15)
        small_font = ImageFont.load_default(size=12)
        labels = readout_labels or {}
        times = np.asarray([r["time_s"] for r in rows])
        input_times = np.asarray([r["input_time_s"] for r in rows])
        with imageio.get_writer(str(path), fps=25, codec="libx264", macro_block_size=8) as writer:
            for frame, frame_t in zip(frames, self._frame_times_s, strict=True):
                canvas = Image.new("RGB", (960, 480), "#f5f4f0")
                canvas.paste(Image.fromarray(frame), (0, 0))
                draw = ImageDraw.Draw(canvas)
                applied = rows[max(0, int(np.searchsorted(input_times, frame_t, side="right") - 1))]
                completed_idx = int(np.searchsorted(times, frame_t, side="right") - 1)
                neural = rows[completed_idx] if completed_idx >= 0 else None
                lines = [
                    label.upper(),
                    f"Body time: {frame_t:.3f} s",
                    "Playback: 0.2x",
                    "",
                    f"Touch L/R: {applied['touch'][0]:.2f} / {applied['touch'][1]:.2f}",
                    f"Applied mode: {applied['behavior']}",
                    f"CPG L/R: {applied['drive'][0]:.2f} / {applied['drive'][1]:.2f}",
                ]
                if "groom_strength" in applied:
                    lines.append(f"Foreleg activation: {applied['groom_strength']:.2f}")
                lines.extend(["", "Last completed neural window:"])
                for line_idx, line in enumerate(lines):
                    draw.text((654, 18 + line_idx * 23), line, fill="#20262b", font=font)
                y = 18 + len(lines) * 23
                if neural and neural["rates_hz"]:
                    for neuron, rate in neural["rates_hz"].items():
                        name = labels.get(neuron, neuron)
                        draw.text(
                            (654, y), f"{name[:34]}: {rate:.0f} Hz", fill="#20262b", font=small_font
                        )
                        y += 19
                else:
                    draw.text(
                        (654, y), "No completed neural sample", fill="#20262b", font=small_font
                    )
                draw.text(
                    (654, 444),
                    "Encoder / motor primitive: hand-designed",
                    fill="#555555",
                    font=small_font,
                )
                draw.text(
                    (654, 462),
                    "No natural behavior or autonomy claim",
                    fill="#555555",
                    font=small_font,
                )
                writer.append_data(np.asarray(canvas))

    def close(self) -> None:
        self.sim.close()  # also closes the eye renderer

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
