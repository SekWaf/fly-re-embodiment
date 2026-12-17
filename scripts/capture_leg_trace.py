"""Capture headless body-only FlyGym traces for held-still sensory replay."""

import argparse
import math
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import mujoco
import numpy as np
import psutil
from flygym.anatomy import BodySegment

from fly_reembodiment.interfaces import MotorCommand
from fly_reembodiment.parts import turn_to_drive
from fly_reembodiment.physics import FEET, FlyGymBody

ROOT = Path(__file__).resolve().parents[1]
SEGMENTS = ("tibia", "tarsus1", "tarsus2", "tarsus3", "tarsus4", "tarsus5")
SAMPLE_S = 0.001
SETTLE_S = 0.5
MIN_FREE_GIB = 8


def check_memory() -> float:
    available = psutil.virtual_memory().available / 2**30
    if available < MIN_FREE_GIB:
        raise RuntimeError(f"Available RAM dropped to {available:.2f} GiB (minimum 8 GiB)")
    return available


class LegSampler:
    def __init__(self, body: FlyGymBody):
        self.model = model = body.sim.mj_model
        self.source = body.sim.mj_data
        self.data = mujoco.MjData(model)
        self.thorax = model.body(f"{body.fly.name}/c_thorax").id

        joints = body.fly.get_jointdofs_order()
        leg_joints = [
            [dof for dof in joints if dof.child.name.startswith(f"{leg}_")] for leg in FEET
        ]
        if any(len(dofs) != 11 for dofs in leg_joints):
            raise RuntimeError("Expected 11 stock leg hinges per leg")
        self.joint_names = np.array([[dof.name for dof in dofs] for dofs in leg_joints])
        joint_ids = np.array(
            [
                [model.joint(body.fly.jointdof_to_mjcfjoint[dof].name).id for dof in dofs]
                for dofs in leg_joints
            ]
        )
        self.qpos_ids = model.jnt_qposadr[joint_ids]
        self.qvel_ids = model.jnt_dofadr[joint_ids]
        knee_names = [f"{leg}_trochanterfemur-{leg}_tibia-pitch" for leg in FEET]
        knee_columns = [
            list(names).index(knee)
            for names, knee in zip(self.joint_names, knee_names, strict=True)
        ]
        self.knee_joints = joint_ids[np.arange(len(FEET)), knee_columns]
        self.angle_bodies = np.array(
            [
                [model.body(f"{body.fly.name}/{leg}_{segment}").id for leg in FEET]
                for segment in ("trochanterfemur", "tibia", "tarsus1")
            ]
        )

        self.contact_geoms = {}
        for leg_index, leg in enumerate(FEET):
            for segment_index, segment in enumerate(SEGMENTS):
                geoms = body.fly.bodyseg_to_mjcfgeom[BodySegment(f"{leg}_{segment}")]
                for geom in geoms:
                    self.contact_geoms[model.geom(geom.name).id] = (leg_index, segment_index)
        self.ground_geoms = {model.geom(geom.name).id for geom in body.sim.world.ground_geoms}
        self.wrench = np.zeros(6)

    def record(self, trace: dict, i: int) -> None:
        data = self.data
        # mj_step integrates qpos/qvel after evaluating geometry and constraints. Refresh
        # those on a copy so all fields use the completed state and gait state is untouched.
        mujoco.mj_copyData(data, self.model, self.source)
        mujoco.mj_forward(self.model, data)
        trace["joint_angle_rad"][i] = data.qpos[self.qpos_ids]
        trace["joint_velocity_rad_s"][i] = data.qvel[self.qvel_ids]

        hip, knee, ankle = data.xpos[self.angle_bodies]
        femur, tibia = hip - knee, ankle - knee
        cross = np.cross(femur, tibia)
        cross_norm = np.linalg.norm(cross, axis=1)
        trace["feti_angle_rad"][i] = np.arctan2(cross_norm, np.sum(femur * tibia, axis=1))
        # Both vectors co-rotate with the femur. Only knee pitch changes their angle.
        pitch_projection = np.sum(cross * data.xaxis[self.knee_joints], axis=1) / cross_norm
        trace["feti_rate_rad_s"][i] = (
            pitch_projection * data.qvel[self.model.jnt_dofadr[self.knee_joints]]
        )
        trace["body_position_mm"][i] = data.xpos[self.thorax]
        axes = data.xmat[self.thorax].reshape(3, 3)
        trace["body_heading_rad"][i] = math.atan2(axes[1, 0], axes[0, 0])

        for contact_id in range(data.ncon):
            contact = data.contact[contact_id]
            if contact.exclude or contact.efc_address < 0:
                continue
            if contact.geom1 in self.ground_geoms:
                segment, sign = self.contact_geoms.get(contact.geom2), 1
            elif contact.geom2 in self.ground_geoms:
                segment, sign = self.contact_geoms.get(contact.geom1), -1
            else:
                continue
            if segment is not None:
                mujoco.mj_contactForce(self.model, data, contact_id, self.wrench)
                force = contact.frame.reshape(3, 3).T @ self.wrench[:3]
                trace["contact_force_xyz_un"][i][segment] += sign * force
                trace["contact"][i][segment] = True


def capture(duration_s: float, command: MotorCommand, seed: int) -> tuple[dict, float]:
    min_free = check_memory()
    with FlyGymBody(seed=seed, render=False, vision=False) as body:
        sampler = LegSampler(body)
        samples = round(duration_s / SAMPLE_S)
        leg_shape = (samples, len(FEET))
        contact_shape = (*leg_shape, len(SEGMENTS))
        joint_shape = (samples, *sampler.joint_names.shape)
        trace = {
            "time_s": (np.arange(samples) + 1) * SAMPLE_S,
            "leg_names": np.array(FEET),
            "joint_names": sampler.joint_names,
            "segment_names": np.array(SEGMENTS),
            "sample_interval_s": SAMPLE_S,
            "physics_timestep_s": body.timestep,
            "discarded_settling_s": SETTLE_S,
            "seed": seed,
            "drive_left_right": np.array([command.left, command.right]),
            "behavior": command.behavior,
            "joint_angle_rad": np.empty(joint_shape),
            "joint_velocity_rad_s": np.empty(joint_shape),
            "feti_angle_rad": np.empty(leg_shape),
            "feti_rate_rad_s": np.empty(leg_shape),
            "contact_force_xyz_un": np.zeros((*contact_shape, 3)),
            "contact": np.zeros(contact_shape, dtype=bool),
            "body_position_mm": np.empty((samples, 3)),
            "body_heading_rad": np.empty(samples),
        }
        for _ in range(round(SETTLE_S / 0.1)):
            min_free = min(min_free, check_memory())
            body.advance_command(0.1, command)
        for i in range(samples):
            if i % 100 == 0:
                min_free = min(min_free, check_memory())
            body.advance_command(SAMPLE_S, command)
            sampler.record(trace, i)
        min_free = min(min_free, check_memory())

    for name, values in trace.items():
        if np.issubdtype(np.asarray(values).dtype, np.number) and not np.isfinite(values).all():
            raise RuntimeError(f"Nonfinite values in {name}")
    return trace, min_free


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "runs" / "leg-trace")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (ROOT / "configs" / "food.toml").open("rb") as config:
        settings = tomllib.load(config)
    arms = [("stand", 2.0, MotorCommand(behavior="hold"))]
    for name, turn in (("straight", 0.0), ("left", 0.5), ("right", -0.5)):
        drive = turn_to_drive(turn, settings["base_drive"], settings["max_reverse"])
        arms.append((name, 3.0, MotorCommand(*drive, behavior="walk")))

    started = perf_counter()
    for name, duration, command in arms:
        arm_started = perf_counter()
        trace, min_free = capture(duration, command, args.seed)
        path = args.output_dir / f"{name}.npz"
        with TemporaryDirectory(dir=path.parent) as temp_dir:
            temporary = Path(temp_dir) / path.name
            np.savez_compressed(temporary, **trace)
            min_free = min(min_free, check_memory())
            temporary.replace(path)
        print(
            f"{path.name}: {trace['time_s'].size} rows, {path.stat().st_size:,} bytes, "
            f"{perf_counter() - arm_started:.2f} s, min RAM {min_free:.2f} GiB",
            flush=True,
        )
    print(f"Total capture and save: {perf_counter() - started:.2f} s", flush=True)


if __name__ == "__main__":
    main()
