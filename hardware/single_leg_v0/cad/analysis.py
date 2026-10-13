"""Quasi-static estimates for the single-leg bench, not a motor thermal model."""

import json
import math
from pathlib import Path


def forward(hip_deg, knee_deg, cfg):
    h, k = map(math.radians, (hip_deg, knee_deg))
    f, t = cfg["femur_mm"], cfg["tibia_mm"]
    return f * math.cos(h) + t * math.cos(h + k), f * math.sin(h) + t * math.sin(h + k)


def inverse(x_mm, z_mm, cfg):
    f, t = cfg["femur_mm"], cfg["tibia_mm"]
    d = (x_mm**2 + z_mm**2 - f**2 - t**2) / (2 * f * t)
    if not -1 <= d <= 1:
        raise ValueError("Unreachable foot point")
    k = -math.acos(d)
    h = math.atan2(z_mm, x_mm) - math.atan2(t * math.sin(k), f + t * math.cos(k))
    return math.degrees(h), math.degrees(k)


def static_torques(hip_deg, knee_deg, force_N, cfg):
    if not math.isfinite(force_N) or force_N < 0:
        raise ValueError("Require finite nonnegative vertical force")
    x, _ = forward(hip_deg, knee_deg, cfg)
    knee_lever = cfg["tibia_mm"] * math.cos(math.radians(hip_deg + knee_deg))
    # Upper-bound addition: actual foot reaction and segment weight may oppose.
    # Allowances intentionally overestimate the CAD moving masses; never subtract them.
    hip_weight = cfg["hip_moving_mass_allowance_kg"] * 9.81 * cfg["hip_moving_com_arm_m"]
    knee_weight = cfg["knee_moving_mass_allowance_kg"] * 9.81 * cfg["knee_moving_com_arm_m"]
    return abs(force_N * x / 1000) + hip_weight, abs(force_N * knee_lever / 1000) + knee_weight


def evaluate(cfg):
    _, h, k = cfg["neutral_deg"]
    x, z = forward(h, k, cfg)
    grid = []
    excluded = []
    for gx in range(35, 56, 5):
        for gz in range(-85, -69, 5):
            gh, gk = inverse(gx, gz, cfg)
            within = all(
                lo <= q <= hi for q, (lo, hi) in zip((gh, gk), cfg["unloaded_limits_deg"][1:])
            )
            if not within:
                excluded.append([gx, gz, gh, gk])
                continue
            th, tk = static_torques(gh, gk, 2.0, cfg)
            grid.append(
                {
                    "x_mm": gx,
                    "z_mm": gz,
                    "hip_deg": gh,
                    "knee_deg": gk,
                    "hip_torque_Nm": th,
                    "knee_torque_Nm": tk,
                }
            )
    e_h, e_k = static_torques(0, 0, 2, cfg)
    return {
        "revision": cfg["revision"],
        "physical_validation": False,
        "model": "vertical foot force + conservative moving-weight allowances; no dynamics/friction/thermal validation",
        "neutral": {
            "foot_x_from_hip_mm": x,
            "foot_z_from_hip_mm": z,
            "foot_x_from_yaw_mm": cfg["coxa_mm"] + x,
            "foot_height_above_base_bottom_mm": cfg["yaw_output_height_mm"]
            + cfg["hip_z_from_yaw_output_mm"]
            + z,
            "hip_torque_at_2N_Nm": static_torques(h, k, 2, cfg)[0],
        },
        "loaded_grid": {
            "max_hip_torque_Nm": max(p["hip_torque_Nm"] for p in grid),
            "max_knee_torque_Nm": max(p["knee_torque_Nm"] for p in grid),
            "points": grid,
            "excluded_by_joint_limits": excluded,
            "note": "a sampled planar envelope, not a full collision-free gait workspace",
        },
        "full_extension_2N": {"hip_torque_Nm": e_h, "knee_torque_Nm": e_k, "permitted": False},
        "whole_robot_tripod": {
            "mass_assumption_kg": 0.75,
            "middle_leg_weight_fraction": 0.42,
            "force_N": 0.75 * 9.81 * 0.42,
            "hip_torque_at_55mm_plus_weight_Nm": 0.75 * 9.81 * 0.42 * 0.055 + 0.075 * 9.81 * 0.035,
            "accepted": False,
        },
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    report = evaluate(json.loads((root / "design.json").read_text()))
    (root / "generated/load_analysis.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "loaded_grid"}, indent=2))
