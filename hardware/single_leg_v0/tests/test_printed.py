"""Geometric regressions for the printable variant, independent of vendor CAD."""

import sys
from pathlib import Path

import cadquery as cq
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cad"))


def test_print_pose_preserves_shape_and_places_rotated_part_on_bed():
    from build_printed import print_pose

    original = cq.Solid.makeBox(20, 12, 8, cq.Vector(-50, 30, -10))
    result = print_pose(original, [0, 90, 0])
    bounds = result.BoundingBox()
    assert [bounds.xmin, bounds.ymin, bounds.zmin] == pytest.approx([0, 0, 0], abs=1e-6)
    assert [bounds.xlen, bounds.ylen, bounds.zlen] == pytest.approx([8, 12, 20])
    assert result.Volume() == pytest.approx(original.Volume())
    assert result.isValid() and len(result.Solids()) == 1


@pytest.mark.parametrize("name,axis_x,axis_z", [
    ("SL02P_yaw_carrier", 45, -14.5),
    ("SL03P_femur_yoke", 50, 0),
])
def test_printed_cage_clears_case_without_scaling_joint_geometry(name, axis_x, axis_z):
    import build
    from build_printed import make_leg_parts

    part = make_leg_parts()[name]
    # A 23.48-mm probe must fit the new 23.50-mm cavity, while the R1
    # 23.00-mm cavity would fail this check. Keep probe away from shaft/windows.
    probe = build.box(axis_x - 22, axis_x - 18, -11.74, 11.74,
                      axis_z - 5, axis_z + 5)
    assert part.intersect(probe).Volume() < 1e-6
    original = build.make_parts()[name.replace("P_", "_")]
    assert original.intersect(probe).Volume() > 1
    assert part.BoundingBox().xlen == pytest.approx(original.BoundingBox().xlen)
    assert part.isValid() and len(part.Solids()) == 1


def test_rigid_foot_exports_closed_mesh_and_has_m3_pilot_with_bottom_clearance(tmp_path):
    import build
    from build_printed import make_leg_parts, print_pose
    from stl_audit import audit_stl

    cap = make_leg_parts()["SL05P_tip_cap"]
    path = tmp_path / "cap.stl"
    cq.exporters.export(print_pose(cap, [0, -90, 0]), str(path), tolerance=0.04, angularTolerance=0.1)
    assert audit_stl(path)["passed"]
    # 4 mm of nominal stud entry plus 0.5 mm of blind-hole bottom allowance.
    pilot = build.cylinder(1.24, 4.49, (61, 0, 0), (1, 0, 0))
    assert cap.intersect(pilot).Volume() < 1e-5
    pilot_wall = build.cylinder(1.35, 4, (61, 0, 0), (1, 0, 0)).cut(pilot)
    assert cap.intersect(pilot_wall).Volume() > 1


def test_p1_broad_phase_retains_reference_collision_results():
    import build
    from check_cad import pose_checks as reference_checks
    from check_printed import pose_checks

    shapes = {
        "a": build.box(0, 10, 0, 10, 0, 10),
        "b": build.box(9, 11, 2, 8, 2, 8),
        "touching": build.box(0, 10, 10, 11, 0, 10),
        "far": build.box(20, 21, 20, 21, 20, 21),
    }
    assert pose_checks(shapes) == reference_checks(shapes, 0.1)
    assert sum(row["unexpected_penetration"] for row in pose_checks(shapes)) == 1
