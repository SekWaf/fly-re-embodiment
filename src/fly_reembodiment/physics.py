"""FlyGym 2.x adapter using the released hybrid controller, not a learned policy."""

import math
import os
import sys
from pathlib import Path

import numpy as np

from .interfaces import MotorCommand, Observation


class FlyGymBody:
    def __init__(self, *, seed: int = 0, render: bool = False):
        from flygym import Simulation
        from flygym.anatomy import BodySegment, ContactBodiesPreset
        from flygym.compose import FlatGroundWorld
        from flygym.utils.math import Rotation3D
        from flygym_demo.complex_terrain import (
            HybridTurningController,
            LocomotionAction,
            PreprogrammedSteps,
            apply_locomotion_action,
            make_locomotion_fly,
        )

        self.fly = make_locomotion_fly(name="fly", add_adhesion=True, colorize=True)
        cam = self.fly.add_tracking_camera(
            name="body_cam",
            pos_offset=(-0.5, -7.5, 0.0),
            rotation=Rotation3D("euler", (1.57, 0.0, 0.0)),
            fovy=35.0,
        )
        world = FlatGroundWorld()
        world.add_fly(
            self.fly,
            [0, 0, 0.8],
            Rotation3D("quat", [1, 0, 0, 0]),
            bodysegs_with_ground_contact=ContactBodiesPreset.TIBIA_TARSUS_ONLY,
            add_ground_contact_sensors=False,
        )
        self.sim = Simulation(world)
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
        apply_locomotion_action(
            self.sim,
            self.fly.name,
            LocomotionAction(
                joint_angles=steps.default_pose_by_dof_order(order),
                adhesion_onoff=np.ones(6, dtype=bool),
            ),
        )
        self.sim.warmup()
        self._thorax_idx = self.fly.get_bodysegs_order().index(BodySegment("c_thorax"))
        self._antenna_indices = [
            self.fly.get_bodysegs_order().index(BodySegment(s))
            for s in ("l_funiculus", "r_funiculus")
        ]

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

    def foreleg_angles(self) -> tuple[float, ...]:
        # get_joint_angles includes passive tarsi, so resolve active DOFs explicitly.
        all_dofs = self.fly.get_jointdofs_order()
        q = self.sim.get_joint_angles(self.fly.name)
        return tuple(float(q[all_dofs.index(self._dof_order[i])]) for i in self._foreleg_indices)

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
        from flygym_demo.complex_terrain import LocomotionAction, apply_locomotion_action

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
            apply_locomotion_action(self.sim, self.fly.name, LocomotionAction(angles, adhesion))
            self.sim.step()
            self._steps += 1
            if self._render and self.sim.render_as_needed():
                self._frame_times_s.append(self._steps * self.timestep)
        if not np.isfinite(self.sim.mj_data.qpos).all():
            raise RuntimeError("MuJoCo returned nonfinite joint positions")

    def advance(self, duration_s: float, drive: tuple[float, float]) -> None:
        from flygym_demo.complex_terrain import (
            HybridControllerObservation,
            apply_locomotion_action,
        )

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
        for _ in range(steps):
            obs = HybridControllerObservation.from_sim(self.sim, self.fly.name)
            action = self.controller.step(drive_array, obs)
            apply_locomotion_action(self.sim, self.fly.name, action)
            self.sim.step()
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
        self.sim.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
