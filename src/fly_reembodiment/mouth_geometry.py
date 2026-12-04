"""Physical contact between the articulated labellar lobes and a flat food film."""

import numpy as np


def _closest_point(ellipse, point):
    """Closest point to a planar offset on or inside a centered ellipse."""
    variances, basis = np.linalg.eigh(ellipse)
    offset = basis.T @ point
    if np.sum(offset**2 / variances) <= 1:
        return point
    low, high = 0.0, float(np.linalg.norm(np.sqrt(variances) * offset))
    for _ in range(48):
        scale = (low + high) / 2
        if np.sum(variances * (offset / (variances + scale))**2) > 1:
            low = scale
        else:
            high = scale
    return basis @ (variances * offset / (variances + high))


def _lobe_touches_film(lobe, patch, radius, height):
    center = np.asarray(lobe["center_mm"], dtype=float)
    axes = np.asarray(lobe["axes_mm"], dtype=float)
    if (
        center.shape != (3,) or axes.shape != (3, 3)
        or not np.isfinite(center).all() or not np.isfinite(axes).all()
        or np.linalg.det(axes) <= 0
    ):
        raise ValueError("Invalid labellar lobe geometry")
    shape = axes @ axes.T
    extent = np.sqrt(shape[2, 2])
    floor, surface = -center[2], height - center[2]
    if floor > extent or surface < -extent:
        return False

    # If the lowest point is inside the patch, its path towards the center may
    # already witness the intersection. Otherwise check the full projected cap.
    offset = patch - center[:2]
    slope = shape[:2, 2] / shape[2, 2]
    z = np.clip(-extent, floor, surface)
    if np.linalg.norm(z * slope - offset) <= radius:
        return True

    above = shape[:2, :2]
    nearest = _closest_point(above, offset)
    if np.linalg.norm(nearest - offset) > radius:
        return False
    projected_z = shape[2, :2] @ np.linalg.solve(above, nearest)
    if floor <= projected_z <= surface:
        return True

    # A minimum excluded by the height range must reach one of its boundaries.
    # At a fixed height an ellipsoid slices to a translated, scaled ellipse.
    section = above - np.outer(shape[:2, 2], slope)
    for z in (floor, surface):
        scale = 1 - (z / extent)**2
        if scale < 0:
            continue
        point = offset - z * slope
        nearest = _closest_point(scale * section, point) if scale else 0.0
        if np.linalg.norm(nearest - point) <= radius:
            return True
    return False


def labellar_surface_wet(lobes, center_mm, radius_mm, liquid_height_mm):
    """Whether either moving ellipsoid intersects the cylindrical food volume."""
    left, right = lobes
    patch = np.asarray(center_mm, dtype=float)
    contacts = [_lobe_touches_film(lobe, patch, radius_mm, liquid_height_mm) for lobe in (left, right)]
    return any(contacts)
