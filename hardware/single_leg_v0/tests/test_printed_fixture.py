"""Vendor-independent assembly and manufacturing checks for the printed frame.

These tests inspect solids in their assembled/printing coordinates. They do not
establish strength, layer adhesion, tolerances of received parts, or motor sweep.
Socket probes deliberately omit fasteners: they check external access through
printed structure, not the socket's internal recess or ability to grip a nut.
"""

import itertools
import sys
from pathlib import Path

import cadquery as cq
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cad"))

OVERLAP_LIMIT_MM3 = 0.1
BRIM_PER_SIDE_MM = 5.0
BUILD_SPACE_MM = (220.0, 220.0, 250.0)
SOCKET_RADIUS_MM = 8.0


def _overlap(a, b):
    """Exact common volume, with a bounding-box shortcut for separated pairs."""
    aa, bb = a.BoundingBox(), b.BoundingBox()
    if any(
        getattr(aa, axis + "max") <= getattr(bb, axis + "min")
        or getattr(bb, axis + "max") <= getattr(aa, axis + "min")
        for axis in "xyz"
    ):
        return 0.0
    return max(0.0, a.intersect(b).Volume())


def _collisions(shapes):
    return [
        (na, nb, volume)
        for (na, a), (nb, b) in itertools.combinations(shapes.items(), 2)
        if (volume := _overlap(a, b)) > OVERLAP_LIMIT_MM3
    ]


def _socket_probe(nut, z_min, z_max):
    center = nut.Center()
    return cq.Solid.makeCylinder(
        SOCKET_RADIUS_MM, z_max - z_min, cq.Vector(center.x, center.y, z_min)
    )


def _require_tool_access(probe, structure):
    blocked = [
        (name, volume)
        for name, shape in structure.items()
        if (volume := _overlap(probe, shape)) > OVERLAP_LIMIT_MM3
    ]
    assert not blocked, f"OD16 socket path blocked by printed structure: {blocked}"


@pytest.fixture(scope="module")
def frame():
    import printed_fixture as fixture

    parts = fixture.make_fixture_parts()
    structure = fixture.fixture_instances(parts)
    structure["root_mount"] = parts["SL01P_root_mount"].translate(
        (0, 0, fixture.YAW_HEIGHT)
    )
    return parts, structure, fixture.hardware_envelopes()


def test_fixture_parts_are_single_solids_and_fit_bed_with_brim(frame):
    from build_printed import print_pose
    from printed_fixture import PRINT_METADATA

    parts, _, _ = frame
    assert parts, "No fixture geometry was generated"
    for name, shape in parts.items():
        assert shape.isValid() and len(shape.Solids()) == 1, name
        posed = print_pose(shape, PRINT_METADATA[name]["print_rotation_deg"])
        assert posed.isValid() and len(posed.Solids()) == 1, name
        assert posed.Volume() == pytest.approx(shape.Volume(), abs=1e-5), name
        bounds = posed.BoundingBox()
        assert [bounds.xmin, bounds.ymin, bounds.zmin] == pytest.approx(
            [0, 0, 0], abs=1e-5
        ), name
        required_space = (
            bounds.xlen + 2 * BRIM_PER_SIDE_MM,
            bounds.ylen + 2 * BRIM_PER_SIDE_MM,
            bounds.zlen,
        )
        assert all(
            used <= available + 1e-5
            for used, available in zip(required_space, BUILD_SPACE_MM)
        ), (name, required_space)


def test_complete_frame_and_all_m5_envelopes_have_no_interpenetration(frame):
    _, structure, hardware = frame
    # Procurement/assembly quantities: 20 printed pieces including the root,
    # plus 2 rods, 2 bolts, 6 nuts, and 8 washers. No vendor solids are loaded.
    assert len(structure) == 20
    assert len(hardware) == 18
    assert not structure.keys() & hardware.keys()
    assembled = {**structure, **hardware}
    assert all(s.isValid() and len(s.Solids()) == 1 for s in assembled.values())
    assert not (collisions := _collisions(assembled)), collisions


@pytest.mark.parametrize("kind", ["rod", "beam"])
@pytest.mark.parametrize("side", [1, 2])
def test_bottom_socket_reaches_full_nut_from_below_table(frame, kind, side):
    _, structure, hardware = frame
    nut = hardware[f"M5_{kind}_bottom_nut_{side}"]
    bounds = nut.BoundingBox()
    assert bounds.zmin > 0, "Bottom nut protrudes below the table plane"
    # Test the whole approach and engagement length, not just the pocket mouth.
    probe = _socket_probe(nut, -25, bounds.zmax)
    _require_tool_access(probe, structure)


@pytest.mark.parametrize("side", [1, 2])
def test_root_top_socket_has_an_unobstructed_approach(frame, side):
    _, structure, hardware = frame
    nut = hardware[f"M5_rod_top_nut_{side}"]
    rod = hardware[f"M5_rod_{side}_envelope"]
    top = max(s.BoundingBox().zmax for s in structure.values())
    approach_top = max(top, rod.BoundingBox().zmax) + 30
    probe = _socket_probe(nut, nut.BoundingBox().zmin, approach_top)
    _require_tool_access(probe, structure)
    assert rod.BoundingBox().zmax > nut.BoundingBox().zmax
    # A real socket must also clear the exposed threaded rod internally; that
    # procurement dimension is separate from this structure-only OD16 sweep.


@pytest.mark.parametrize("side", [1, 2])
def test_column_stack_reaches_root_at_250_mm_with_real_face_contact(frame, side):
    _, structure, _ = frame
    foot = structure[f"printed_foot_{side}"]
    lower = structure[f"printed_column_{side}_1"]
    upper = structure[f"printed_column_{side}_2"]
    root = structure["root_mount"]
    assert foot.BoundingBox().zmin == pytest.approx(0, abs=1e-5)
    assert lower.BoundingBox().zmin == pytest.approx(foot.BoundingBox().zmax, abs=1e-5)
    assert upper.BoundingBox().zmin == pytest.approx(lower.BoundingBox().zmax, abs=1e-5)
    assert upper.BoundingBox().zmax == pytest.approx(250, abs=1e-5)
    assert root.BoundingBox().zmin == pytest.approx(250, abs=1e-5)
    for bottom, top in ((foot, lower), (lower, upper), (upper, root)):
        assert bottom.distance(top) < 1e-5, "Stack has a gap despite matching heights"
        assert _overlap(bottom, top) <= OVERLAP_LIMIT_MM3
        # A tiny virtual 0.05-mm closing motion must encounter broad bearing
        # area, rather than accepting only an edge or pin touching the next part.
        bearing_area = _overlap(bottom, top.translate((0, 0, -0.05))) / 0.05
        assert bearing_area > 500, f"Insufficient coincident bearing area: {bearing_area}"


def test_clamping_hardware_stays_above_table_and_spans_both_nuts(frame):
    _, _, hardware = frame
    assert min(s.BoundingBox().zmin for s in hardware.values()) >= -1e-5
    for side in (1, 2):
        rod = hardware[f"M5_rod_{side}_envelope"].BoundingBox()
        low = hardware[f"M5_rod_bottom_nut_{side}"].BoundingBox()
        high = hardware[f"M5_rod_top_nut_{side}"].BoundingBox()
        assert rod.zmin < low.zmin < low.zmax < high.zmin < high.zmax < rod.zmax
