"""Fit and apply backward foot trajectories without reversing gait phase."""

import math

import mujoco
import numpy as np
from flygym_demo.complex_terrain import LocomotionAction
from flygym_demo.complex_terrain.common import dof_spec_to_jointdof
from scipy.interpolate import CubicSpline

STRIDE_DRIVE = 0.43


def leg_dofs(controller, leg):
    return [dof_spec_to_jointdof(leg, spec) for spec in controller.preprogrammed_steps.dofs_per_leg]


def fit_reflected_strides(body):
    """Fit the fore-aft reflection of each leg's foot path in a separate MuJoCo state."""
    model = body.sim.mj_model
    data = mujoco.MjData(model)
    data.qpos[:] = body.sim.mj_data.qpos
    data.qpos[:7] = (0, 0, 0.8, 1, 0, 0, 0)
    steps = body.controller.preprogrammed_steps
    phases = np.linspace(0, math.tau, 49)
    jacobian = np.zeros((3, model.nv))
    damping = 0.05**2 * np.eye(3)
    curves = {}
    for leg in body.controller.legs:
        joint_ids = []
        for dof in leg_dofs(body.controller, leg):
            path = f"fly/{dof.parent.name}-{dof.child.name}-{dof.axis.value}"
            joint_ids.append(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, path))
        if min(joint_ids) < 0:
            raise ValueError(f"Missing joints on {leg}")
        foot = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, f"fly/{leg}_tarsus5")
        if foot < 0:
            raise ValueError(f"Missing tarsus on {leg}")
        qpos = model.jnt_qposadr[joint_ids]
        velocity_dofs = model.jnt_dofadr[joint_ids]
        neutral = steps.get_joint_angles(leg, 0.0, 0.0)
        data.qpos[qpos] = neutral
        mujoco.mj_fwdPosition(model, data)
        x_neutral = data.xpos[foot, 0]
        angles, foot_error = [], []
        for phase in phases:
            natural = steps.get_joint_angles(leg, phase, STRIDE_DRIVE)
            data.qpos[qpos] = natural
            mujoco.mj_fwdPosition(model, data)
            target = data.xpos[foot].copy()
            target[0] = 2 * x_neutral - target[0]
            for _ in range(20):
                error = target - data.xpos[foot]
                if np.linalg.norm(error) < 0.01:
                    break
                mujoco.mj_jacBody(model, data, jacobian, None, foot)
                jac = jacobian[:, velocity_dofs]
                correction = jac.T @ np.linalg.solve(jac @ jac.T + damping, error)
                data.qpos[qpos] += np.clip(correction, -0.18, 0.18)
                for j, index in zip(joint_ids, qpos, strict=True):
                    if model.jnt_limited[j]:
                        data.qpos[index] = np.clip(data.qpos[index], *model.jnt_range[j])
                mujoco.mj_fwdPosition(model, data)
            angles.append(data.qpos[qpos].copy())
            foot_error.append(float(np.linalg.norm(target - data.xpos[foot])))
        if round(max(foot_error), 3) > 0.02:
            raise ValueError(
                f"Reflected stride fit exceeds 0.02 mm on {leg}: {max(foot_error):.4f}"
            )
        angles[-1] = angles[0]
        curves[leg] = CubicSpline(phases, np.array(angles), axis=0, bc_type="periodic")
    return curves


def reflected_stride_step(controller, curves, drive, observation):
    action = controller.step(np.abs(drive), observation)
    if min(drive) >= 0:
        return action
    angles = action.joint_angles.copy()
    steps = controller.preprogrammed_steps
    for index, leg in enumerate(controller.legs):
        if drive[index // 3] >= 0:
            continue
        phase = controller.cpg_network.curr_phases[index] % math.tau
        amplitude = controller.cpg_network.curr_magnitudes[index]
        natural = steps.get_joint_angles(leg, phase, amplitude)
        neutral = steps.get_joint_angles(leg, phase, 0.0)
        mirrored = neutral + (curves[leg](phase) - neutral) * amplitude / STRIDE_DRIVE
        for i, dof in enumerate(leg_dofs(controller, leg)):
            angles[controller.output_dof_order.index(dof)] += mirrored[i] - natural[i]
    return LocomotionAction(angles, action.adhesion_onoff)
