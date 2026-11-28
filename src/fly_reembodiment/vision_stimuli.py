"""Synthetic eye stimuli on FlyVis's hex lattice (numpy only): reference sets and looming disks.

One lattice step (neighbouring columns) is taken as 5 degrees, FlyVis's own nominal column
spacing (Lappalainen et al. 2024; the exact FlyGym value was not looked up: UNVERIFIED), so a
disk of angular half-size theta covers the columns within theta degrees of its centre.
Luminance is 0 (black) .. 1 (white); 0.5 is the grey FlyVis rests at.
"""

import numpy as np

from .vision_flyvis import hex_site_xy

DEG_PER_COLUMN = 5.0
GREY = 0.5


def site_degrees(u, v) -> np.ndarray:
    """(n, 2) position in degrees (right, up) of hex sites; neighbours are sqrt(3) units apart."""
    x, y = hex_site_xy(u, v)
    return np.c_[x, y] * (DEG_PER_COLUMN / np.sqrt(3.0))


def disk_frame(xy_deg, centre, theta_deg, dark=0.0, background=GREY):
    """Disk of angular half-size ``theta_deg`` with a one-column soft edge (area coverage)."""
    d = np.hypot(xy_deg[:, 0] - centre[0], xy_deg[:, 1] - centre[1])
    cover = np.clip((theta_deg - d) / DEG_PER_COLUMN + 0.5, 0.0, 1.0)
    return background + (dark - background) * cover


def loom_angles(lv_s=0.04, duration_s=0.5, step_s=0.02):
    """Half-size (degrees) of a disk of half-width l approaching at speed v, l/v = ``lv_s``:
    theta = atan(l / (v (t_c - t))), the last frame one step before contact."""
    n = round(duration_s / step_s)
    remaining = duration_s - step_s * np.arange(n)
    return np.degrees(np.arctan(lv_s / remaining))


def looming_set(xy_deg, centre=(0.0, 0.0), lv_s=0.04, duration_s=0.5, step_s=0.02):
    """The three pre-registered stimuli as (frames, sites) luminance arrays, one per step.

    loom: expanding dark disk; static: a dark disk of the loom's final size from the first frame;
    recede: the loom's frames in reverse order (a shrinking dark disk)."""
    theta = loom_angles(lv_s, duration_s, step_s)
    loom = np.stack([disk_frame(xy_deg, centre, t) for t in theta])
    static = np.stack([disk_frame(xy_deg, centre, theta[-1])] * len(theta))
    return {"loom": loom, "static": static, "recede": loom[::-1].copy()}


def reference_movies(xy_deg, dt=0.01, speed_deg_s=40.0, flash_s=0.5, edge_dirs=6):
    """FlyVis-style standard stimuli used only to set per-cell-type gains (not behaviour):
    full-field white and black flashes, and light and dark edges moving in ``edge_dirs`` evenly
    spaced directions across the whole field."""
    movies = {}
    n_flash = round(flash_s / dt)
    grey = np.full((n_flash, len(xy_deg)), GREY)
    for name, level in (("flash_on", 1.0), ("flash_off", 0.0)):
        movies[name] = np.concatenate([grey, np.full((n_flash, len(xy_deg)), level), grey])
    radius = float(np.hypot(xy_deg[:, 0], xy_deg[:, 1]).max())
    n_move = round(2 * radius / speed_deg_s / dt)
    for k in range(edge_dirs):
        angle = 2 * np.pi * k / edge_dirs
        along = xy_deg[:, 0] * np.cos(angle) + xy_deg[:, 1] * np.sin(angle)
        for name, level in (("edge_on", 1.0), ("edge_off", 0.0)):
            frames = []
            for i in range(n_move):
                edge = -radius + speed_deg_s * dt * i
                behind = np.clip((edge - along) / DEG_PER_COLUMN + 0.5, 0.0, 1.0)
                frames.append(GREY + (level - GREY) * behind)
            movies[f"{name}_{k * 360 // edge_dirs}"] = np.concatenate([grey, np.stack(frames)])
    return movies
