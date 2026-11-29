"""A smart, smooth camera for the watching video: pure math, no MuJoCo, no rendering.

The camera follows the fly from behind and above, looks toward the current food (so fly
and food are both in frame), widens when the food is far and tightens when it is near,
settles in closer while the fly eats or grooms, and can open with a slow overhead
establishing shot. Every quantity goes through a critically damped smoother with a speed
limit, so the body's step-by-step sway never reaches the picture and nothing swings.

Display only: nothing here feeds back into the simulation. Axes follow MuJoCo's free
camera: ``azimuth`` is the compass direction the camera looks along (0 = +x, 90 = +y),
``elevation`` is negative when looking down, and the camera sits ``distance`` behind
``lookat`` along that direction.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np


def smooth_damp(
    value: float, velocity: float, target: float, smooth_time: float, dt: float, max_speed: float
) -> tuple[float, float]:
    """One step of a critically damped spring toward ``target`` (no overshoot).

    ``smooth_time`` is roughly the time to close most of the gap; ``max_speed`` limits
    how fast ``value`` may move. Returns the new (value, velocity).
    """
    smooth_time = max(1e-4, smooth_time)
    omega = 2.0 / smooth_time
    x = omega * dt
    decay = 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)
    limit = max_speed * smooth_time
    change = float(np.clip(value - target, -limit, limit))
    reached = value - change
    temp = (velocity + omega * change) * dt
    velocity = (velocity - omega * temp) * decay
    result = reached + (change + temp) * decay
    if (target - value > 0.0) == (result > target):  # never run past the target
        result, velocity = target, 0.0
    return float(result), float(velocity)


def wrap_deg(angle: float) -> float:
    """Angle in degrees wrapped to [-180, 180)."""
    return (angle + 180.0) % 360.0 - 180.0


def framing_distance(
    span_mm: float,
    elevation_deg: float,
    fovy_deg: float,
    margin: float = 1.5,
    low: float = 8.0,
    high: float = 34.0,
) -> float:
    """Camera distance that keeps a ground span of ``span_mm`` (fly to food, along the
    view direction) inside the picture's height, with ``margin``, within [low, high].

    Along the view direction the ground is foreshortened by sin(|elevation|); the picture
    shows 2 * distance * tan(fovy / 2) at the look-at point.
    """
    visible_per_distance = 2.0 * math.tan(math.radians(fovy_deg) / 2.0)
    foreshorten = max(0.3, math.sin(math.radians(abs(elevation_deg))))
    need = margin * span_mm * foreshorten / visible_per_distance
    return float(np.clip(need, low, high))


@dataclass(frozen=True)
class CameraStyle:
    """How the camera behaves. Times in seconds, angles in degrees, lengths in mm."""

    name: str = "chase"
    elevation: float = -36.0  # looking down this much while chasing
    side_offset: float = 0.0  # swing the camera to the side of the fly-to-food line
    margin: float = 2.0  # room around fly and food
    near: float = 11.0  # tightest distance (mm)
    far: float = 34.0  # widest distance
    look_weight: float = 0.45  # look-at point: fly + weight x (food - fly), when far
    settle_zoom: float = 0.85  # distance factor while eating or grooming
    settle_orbit: float = 28.0  # slow swing to the side while eating or grooming
    position_time: float = 0.45  # smoothing times
    turn_time: float = 0.8
    zoom_time: float = 1.3
    turn_speed: float = 45.0  # at most this many degrees per second
    zoom_speed: float = 7.0  # at most this many mm per second
    intro_s: float = 0.0  # overhead establishing shot, easing into the chase over this time
    intro_elevation: float = -72.0
    intro_distance: float = 30.0
    pan_elevation: float = -62.0  # looks down from this high while panning to a new food
    lookahead_s: float = 1.5  # while eating, already turn toward the food that comes next
    pan_time: float = 0.7  # a new target food is followed by a pan this fast
    hold_radius: float = 3.0  # nearer than this to the food, the bearing is held
    # The look-at point leads the fly toward the food by at most this share of the ground
    # between the look-at point and the picture's bottom edge, so a fly far from its food (beyond what the widest view frames) stays in
    # the picture instead of the food.
    lead_frac: float = 0.6


CHASE = CameraStyle("chase")
CHASE_INTRO = replace(CHASE, name="chase-intro", intro_s=3.5)
SIDE = CameraStyle(
    "side",
    elevation=-24.0,
    side_offset=52.0,
    near=10.0,
    far=32.0,
    look_weight=0.4,
    settle_orbit=-20.0,
    turn_time=1.3,
    turn_speed=22.0,
)
STYLES = {s.name: s for s in (CHASE, CHASE_INTRO, SIDE)}


def smoothstep(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3.0 - 2.0 * x)


def camera_path(
    times: np.ndarray,
    fly_xy: np.ndarray,
    food_xy: np.ndarray,
    settled: np.ndarray,
    style: CameraStyle,
    fovy_deg: float = 45.0,
    thorax_z: float = 0.4,
) -> dict[str, np.ndarray]:
    """Camera for every sample of a run.

    ``times`` (N, increasing, steps small enough for smoothing, e.g. 20 ms), ``fly_xy``
    and ``food_xy`` (N, 2) in mm, ``settled`` (N, bool: eating or grooming). Returns
    ``lookat`` (N, 3), ``distance``, ``azimuth`` (continuous, not wrapped) and
    ``elevation``, all N long. Deterministic and computed once from the start, so a still
    at any time shows what the video shows there.
    """
    times = np.asarray(times, dtype=float)
    fly_xy = np.asarray(fly_xy, dtype=float)
    food_xy = np.asarray(food_xy, dtype=float)
    n = len(times)
    if n > 1 and style.lookahead_s > 0:
        # The path is computed for the whole run, so while the fly eats the camera can
        # already look at the next food and be turned toward it when the fly walks on.
        ahead = min(n - 1, round(style.lookahead_s / float(times[1] - times[0])))
        shifted = food_xy[np.minimum(np.arange(n) + ahead, n - 1)]
        food_xy = np.where(np.asarray(settled)[:, None], shifted, food_xy)
    lookat = np.zeros((n, 3))
    distance, azimuth, elevation = np.zeros(n), np.zeros(n), np.zeros(n)
    first = food_xy[0] - fly_xy[0]
    held = math.degrees(math.atan2(first[1], first[0]))  # last trustworthy bearing to food
    x, y, az, orbit, dist, el = ([0.0, 0.0] for _ in range(6))
    fx, fy = [food_xy[0, 0], 0.0], [food_xy[0, 1], 0.0]  # the food as the camera sees it
    for i in range(n):
        dt = float(times[i] - times[i - 1]) if i else 0.0
        if i:  # a new target food is a pan across the scene, not a jump
            fx[0], fx[1] = smooth_damp(fx[0], fx[1], food_xy[i, 0], style.pan_time, dt, 60.0)
            fy[0], fy[1] = smooth_damp(fy[0], fy[1], food_xy[i, 1], style.pan_time, dt, 60.0)
        to_food = np.array([fx[0], fy[0]]) - fly_xy[i]
        gap = float(np.hypot(*to_food))
        real_gap = float(np.hypot(*(food_xy[i] - fly_xy[i])))
        if gap > style.hold_radius:
            held = math.degrees(math.atan2(to_food[1], to_food[0]))
        intro = 1.0 - smoothstep(times[i] / style.intro_s) if style.intro_s > 0 else 0.0
        elevation_target = style.elevation + (style.intro_elevation - style.elevation) * intro
        # While the camera pans to a new food it looks down from higher up, so the food
        # behind it is still in view.
        pan_gap = float(np.hypot(food_xy[i, 0] - fx[0], food_xy[i, 1] - fy[0]))
        lift = smoothstep(pan_gap / 8.0)
        elevation_target += lift * (style.pan_elevation - elevation_target)
        settle = 1.0 if settled[i] else 0.0
        side = style.side_offset + settle * style.settle_orbit
        want = framing_distance(
            real_gap + 4.0, elevation_target, fovy_deg, style.margin, style.near, style.far
        )  # +4: the fly's own length and the food's size
        want = max(want * (1.0 - settle * (1.0 - style.settle_zoom)), style.near * 0.8)
        wide = framing_distance(
            real_gap + 4.0,
            style.intro_elevation,
            fovy_deg,
            style.margin,
            style.intro_distance,
            60.0,
        )
        want += (wide - want) * intro
        weight = style.look_weight * min(1.0, real_gap / 10.0)
        weight += (0.5 - weight) * intro  # the establishing shot centres fly and food
        # Ground distance from the look-at point to the picture's bottom edge (the fly is
        # between the camera and the look-at point, so it drifts toward that edge).
        e = math.radians(abs(elevation_target))
        low = min(math.radians(89.0), e + math.radians(fovy_deg) / 2.0)
        near_span = want * (math.cos(e) - math.sin(e) / math.tan(low))
        if weight * real_gap > style.lead_frac * near_span:
            weight = style.lead_frac * near_span / real_gap
        target_xy = fly_xy[i] + weight * (food_xy[i] - fly_xy[i])  # centred on the real food
        if i == 0:  # start settled on the first targets: no swoop in from nowhere
            x[0], y[0] = target_xy
            az[0], orbit[0], dist[0], el[0] = held, side, want, elevation_target
        else:
            x[0], x[1] = smooth_damp(x[0], x[1], target_xy[0], style.position_time, dt, 60.0)
            y[0], y[1] = smooth_damp(y[0], y[1], target_xy[1], style.position_time, dt, 60.0)
            # The bearing swings by the shortest way round, never faster than the limit.
            goal = az[0] + wrap_deg(held - az[0])
            az[0], az[1] = smooth_damp(az[0], az[1], goal, style.turn_time, dt, style.turn_speed)
            orbit[0], orbit[1] = smooth_damp(orbit[0], orbit[1], side, 2.0, dt, 12.0)
            widen = want > dist[0]  # zooming out is quicker than zooming in
            dist[0], dist[1] = smooth_damp(
                dist[0],
                dist[1],
                want,
                style.zoom_time * (0.45 if widen else 1.0),
                dt,
                style.zoom_speed * (6.0 if widen else 1.0),
            )
            el[0], el[1] = smooth_damp(el[0], el[1], elevation_target, 0.6, dt, 45.0)
        lookat[i] = (x[0], y[0], thorax_z)
        distance[i], azimuth[i], elevation[i] = dist[0], az[0] + orbit[0], el[0]
    return {"lookat": lookat, "distance": distance, "azimuth": azimuth, "elevation": elevation}


def sample_path(path: dict[str, np.ndarray], times: np.ndarray, t: float):
    """Camera (lookat, distance, azimuth, elevation) at time ``t``, linear between samples."""
    i = int(np.clip(np.searchsorted(times, t, side="right") - 1, 0, len(times) - 1))
    j = min(i + 1, len(times) - 1)
    a = 0.0 if j == i else float(np.clip((t - times[i]) / (times[j] - times[i]), 0.0, 1.0))
    return (
        (1 - a) * path["lookat"][i] + a * path["lookat"][j],
        float((1 - a) * path["distance"][i] + a * path["distance"][j]),
        float((1 - a) * path["azimuth"][i] + a * path["azimuth"][j]),
        float((1 - a) * path["elevation"][i] + a * path["elevation"][j]),
    )


def project(
    point_xyz: np.ndarray,
    lookat: np.ndarray,
    distance: float,
    azimuth_deg: float,
    elevation_deg: float,
    fovy_deg: float,
    aspect: float,
) -> tuple[float, float, float]:
    """Where a world point lands in the picture: (x, y) in -1..1 (right, up) and its depth.

    Used to check that the fly and the food stay in frame. Pinhole camera, MuJoCo axes.
    """
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    forward = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    right = np.array([math.sin(az), -math.cos(az), 0.0])
    up = np.cross(right, forward)
    eye = np.asarray(lookat, dtype=float) - distance * forward
    v = np.asarray(point_xyz, dtype=float) - eye
    depth = float(v @ forward)
    tan_v = math.tan(math.radians(fovy_deg) / 2.0)
    return (
        float(v @ right / depth / (tan_v * aspect)),
        float(v @ up / depth / tan_v),
        depth,
    )


def settle_flags(flags: np.ndarray, dt: float, window_s: float = 1.2, level: float = 0.2):
    """Calm a flickering eating/grooming signal (grooming switches on and off every few
    20 ms windows): True wherever at least ``level`` of the surrounding ``window_s`` is True."""
    n = max(1, round(window_s / dt))
    a = np.asarray(flags, dtype=float)
    # Zero-pad so a run shorter than the window keeps its length (np.convolve "same"
    # returns the longer of the two inputs); for longer runs the result is unchanged.
    share = np.convolve(np.pad(a, n), np.ones(n) / n, mode="same")[n : n + a.size]
    return share >= level
