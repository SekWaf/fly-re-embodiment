"""Read-only OCCT validation of SL0 CAD; does not certify continuous clearance.

Run from the repository root:
  uv run --project hardware/single_leg_v0 --frozen python hardware/single_leg_v0/cad/check_cad.py
Only the JSON receipt is written. Vendor servo internals are treated as one
assembly per actuator; the explicitly modeled foot thread and cap press fit
are the only excluded inter-part engagements. All other named pairs, including bench fixtures,
are checked. Face contact with zero intersection volume is allowed.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import build
import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface

SOURCE_PATHS = ("cad/build.py", "cad/check_cad.py", "design.json", "vendor/x330_cad.step")


def source_hashes():
    return {
        name: hashlib.sha256((build.ROOT / name).read_bytes()).hexdigest() for name in SOURCE_PATHS
    }


def common_volume(a, b):
    """Use exact B-rep common after conservative axis-aligned broad phase."""
    ba, bb = a.BoundingBox(), b.BoundingBox()
    if any(
        getattr(ba, axis + "max") <= getattr(bb, axis + "min")
        or getattr(bb, axis + "max") <= getattr(ba, axis + "min")
        for axis in "xyz"
    ):
        return 0.0, "disjoint_or_touching_bounds"
    return max(0.0, a.intersect(b).Volume()), "occt_brep_common"


def datum_check(servo):
    axes, planes, hole_axes = [], [], []
    for face in servo.Faces():
        surface = BRepAdaptor_Surface(face.wrapped)
        if face.geomType() == "CYLINDER":
            cylinder = surface.Cylinder()
            point, direction = cylinder.Location(), cylinder.Axis().Direction()
            xyz = [point.X(), point.Y(), point.Z()]
            direction_xyz = [direction.X(), direction.Y(), direction.Z()]
            radius = cylinder.Radius()
            if abs(radius - 8) < 1e-5:
                axes.append({"point_mm": xyz, "direction": direction_xyz})
            if (
                abs(abs(direction.Z()) - 1) < 1e-6
                and min(abs(radius - 0.8), abs(radius - 1)) < 1e-5
            ):
                hole_axes.append({"point_mm": xyz, "radius_mm": radius})
        elif face.geomType() == "PLANE" and face.Area() > 50:
            plane = surface.Plane()
            if abs(abs(plane.Axis().Direction().Z()) - 1) < 1e-6:
                planes.append({"z_mm": plane.Location().Z(), "area_mm2": face.Area()})
    expected = [[x, y] for x in (-22.5, 7.5) for y in (-8, 8)]
    matches = [
        {
            "xy_mm": point,
            "matching_cylinders": [
                row
                for row in hole_axes
                if all(abs(row["point_mm"][i] - point[i]) < 1e-5 for i in range(2))
            ],
        }
        for point in expected
    ]
    axis_ok = any(
        abs(row["point_mm"][0]) < 1e-5
        and abs(row["point_mm"][1]) < 1e-5
        and abs(abs(row["direction"][2]) - 1) < 1e-6
        for row in axes
    )
    front_ok = any(abs(row["z_mm"]) < 1e-5 for row in planes)
    rear_ok = any(abs(row["z_mm"] + 29) < 1e-5 for row in planes)
    valid, solids = servo.isValid(), len(servo.Solids())
    return {
        "passed": valid
        and solids == 15
        and axis_ok
        and front_ok
        and rear_ok
        and all(row["matching_cylinders"] for row in matches),
        "valid": valid,
        "solid_count": solids,
        "source": "vendor/x330_cad.step, transformed by build.vendor_servo()",
        "frame": "yaw output center is (0,0,0), axis Z; stock front horn plane Z=0; rear idler face Z=-29",
        "radius_8_cylinder_axes": axes,
        "axial_planes": planes,
        "body_attachment_pattern_mm": [30, 16],
        "actual_body_hole_axes": matches,
        "metal_horn_installed_offset_verified": False,
    }


def hole_checks(parts, cfg):
    rows = []
    groups = [
        ("SL01_root_mount", "z", 0, 0),
        ("SL02_yaw_carrier", "y", cfg["coxa_mm"], cfg["hip_z_from_yaw_output_mm"]),
        ("SL03_femur_yoke", "y", cfg["femur_mm"], 0),
    ]
    for name, axis, ox, transverse in groups:
        for x in (ox - 22.5, ox + 7.5):
            for cross in (transverse - 8, transverse + 8):
                origin = (x, cross, -100) if axis == "z" else (x, -100, cross)
                direction = (0, 0, 1) if axis == "z" else (0, 1, 0)
                # Smaller than the 2.2-mm clearance bore to avoid coincident faces.
                bore = build.cylinder(1.09, 200, origin, direction)
                ring = build.cylinder(1.8, 200, origin, direction).cut(
                    build.cylinder(1.11, 200, origin, direction)
                )
                obstruction, _ = common_volume(parts[name], bore)
                surrounding, _ = common_volume(parts[name], ring)
                rows.append(
                    {
                        "part": name,
                        "axis": axis,
                        "center_in_face_mm": [x, cross],
                        "probe_diameter_mm": 2.18,
                        "obstruction_mm3": obstruction,
                        "surrounding_material_mm3": surrounding,
                        "passed": obstruction < 1e-5 and surrounding > 1,
                    }
                )
    return rows


def part_checks(parts, output):
    manifest = json.loads((output / "parts_manifest.json").read_text())
    rows = []
    for name, shape in parts.items():
        disk = cq.importers.importStep(str(output / (name + ".step"))).val()
        row = {
            "part": name,
            "build_valid": shape.isValid(),
            "build_solids": len(shape.Solids()),
            "export_valid": disk.isValid(),
            "export_solids": len(disk.Solids()),
            "build_volume_mm3": shape.Volume(),
            "export_volume_mm3": disk.Volume(),
            "manifest_solids": manifest[name]["solid_count"],
            "manifest_volume_mm3": manifest[name]["volume_mm3"],
        }
        row["passed"] = (
            row["build_valid"]
            and row["export_valid"]
            and row["build_solids"] == row["export_solids"] == row["manifest_solids"] == 1
            and abs(row["build_volume_mm3"] - row["export_volume_mm3"]) < 0.01
            and abs(row["build_volume_mm3"] - row["manifest_volume_mm3"]) < 0.01
        )
        rows.append(row)
    return rows


def root_head_geometry(heads, height=0):
    """Check the modeled procurement envelope, not dimensions of received screws."""
    rows = []
    remaining = list(heads.Solids())
    for x in (-22.5, 7.5):
        for y in (-8, 8):
            expected = build.cylinder(2.1, 2, (x, y, height - 30), (0, 0, 1))
            matches = [
                s
                for s in remaining
                if abs(s.Center().x - x) < 1e-5 and abs(s.Center().y - y) < 1e-5
            ]
            difference = None
            if len(matches) == 1:
                actual = matches[0]
                difference = actual.cut(expected).Volume() + expected.cut(actual).Volume()
                remaining.remove(actual)
            rows.append(
                {
                    "center_xy_mm": [x, y],
                    "expected_diameter_mm": 4.2,
                    "expected_z_mm": [height - 30, height - 28],
                    "symmetric_difference_mm3": difference,
                    "passed": difference is not None and abs(difference) < 1e-5,
                }
            )
    return {
        "solid_count": len(heads.Solids()),
        "procurement_envelope_only": True,
        "rows": rows,
        "passed": not remaining and all(row["passed"] for row in rows),
    }


def counterbore_checks(parts, servo, cfg):
    mount = parts["SL01_root_mount"]
    heads = build.pose(parts, servo, cfg["neutral_deg"])["root_fastener_heads_envelope"]
    rows = []
    for x in (-22.5, 7.5):
        for y in (-8, 8):
            bore = build.cylinder(2.19, 1.98, (x, y, -29.99), (0, 0, 1))
            floor = build.cylinder(2.09, 0.2, (x, y, -27.99), (0, 0, 1)).cut(
                build.cylinder(1.11, 0.2, (x, y, -27.99), (0, 0, 1))
            )
            wall = build.cylinder(2.3, 1.98, (x, y, -29.99), (0, 0, 1)).cut(
                build.cylinder(2.21, 1.98, (x, y, -29.99), (0, 0, 1))
            )
            obstruction, _ = common_volume(mount, bore)
            floor_material, _ = common_volume(mount, floor)
            wall_material, _ = common_volume(mount, wall)
            actual_radii = []
            for face in mount.Faces():
                if face.geomType() != "CYLINDER":
                    continue
                cylinder = BRepAdaptor_Surface(face.wrapped).Cylinder()
                point = cylinder.Location()
                bounds = face.BoundingBox()
                if (
                    abs(point.X() - x) < 1e-5
                    and abs(point.Y() - y) < 1e-5
                    and abs(cylinder.Radius() - 2.2) < 1e-5
                    and abs(bounds.zmin + 30) < 1e-5
                    and abs(bounds.zmax + 28) < 1e-5
                ):
                    actual_radii.append(cylinder.Radius())
            rows.append(
                {
                    "center_xy_mm": [x, y],
                    "counterbore_diameter_mm": 4.4,
                    "counterbore_depth_mm": 2,
                    "actual_cylinder_radii_mm": actual_radii,
                    "modeled_head_radial_clearance_mm": min(actual_radii) - 2.1
                    if actual_radii
                    else None,
                    "probe_obstruction_mm3": obstruction,
                    "floor_support_fraction": floor_material / floor.Volume(),
                    "wall_material_fraction": wall_material / wall.Volume(),
                    "note": "Fractions retain any intersection with the central clearance aperture; full annular support is not assumed.",
                    "passed": bool(actual_radii)
                    and obstruction < 1e-5
                    and floor_material > 0.1
                    and wall_material > 0.1,
                }
            )
    head_overlap, _ = common_volume(mount, heads)
    head_geometry = root_head_geometry(heads)
    return {
        "rows": rows,
        "head_geometry": head_geometry,
        "head_mount_overlap_mm3": head_overlap,
        "procurement_conditions_unmeasured": {
            "screw": "M2x6",
            "washer_thickness_mm": 0.5,
            "head_max_diameter_mm": 4.2,
            "head_max_height_mm": 1.5,
        },
        "passed": all(row["passed"] for row in rows)
        and head_geometry["passed"]
        and head_overlap < 1e-5,
    }


def insertion_slot_checks(parts, cfg):
    rows = []
    for name, ox, oz in (
        ("SL02_yaw_carrier", cfg["coxa_mm"], cfg["hip_z_from_yaw_output_mm"]),
        ("SL03_femur_yoke", cfg["femur_mm"], 0),
    ):
        for y0, y1 in ((-14.49, -11.51), (11.51, 14.49)):
            opening = build.box(ox + 0.01, ox + 12.09, y0, y1, oz - 4.99, oz + 4.99)
            # Continuous translation envelope of a hypothetical <=9.5-mm boss.
            # It is a clearance probe, not recovered geometry of the absent shaft.
            sweep = build.union(
                build.box(ox, ox + 12.1, y0, y1, oz - 4.75, oz + 4.75),
                build.cylinder(4.75, y1 - y0, (ox, y0, oz), (0, 1, 0)),
                build.cylinder(4.75, y1 - y0, (ox + 12.1, y0, oz), (0, 1, 0)),
            )
            upper = build.box(ox + 10, ox + 11, y0, y1, oz + 5.01, oz + 5.5)
            lower = build.box(ox + 10, ox + 11, y0, y1, oz - 5.5, oz - 5.01)
            opening_overlap, _ = common_volume(parts[name], opening)
            sweep_overlap, _ = common_volume(parts[name], sweep)
            upper_material, _ = common_volume(parts[name], upper)
            lower_material, _ = common_volume(parts[name], lower)
            rows.append(
                {
                    "part": name,
                    "side_y_mm": [y0, y1],
                    "nominal_opening_local_x_mm": [0, 12.1],
                    "nominal_opening_height_mm": 10,
                    "opening_probe_obstruction_mm3": opening_overlap,
                    "hypothetical_boss_diameter_mm": 9.5,
                    "nominal_radial_allowance_mm": 0.25,
                    "boss_sweep_obstruction_mm3": sweep_overlap,
                    "upper_lip_material_mm3": upper_material,
                    "lower_lip_material_mm3": lower_material,
                    "actual_incoming_boss_measured": False,
                    "passed": opening_overlap < 1e-5
                    and sweep_overlap < 1e-5
                    and upper_material > 0.1
                    and lower_material > 0.1,
                }
            )
    return rows


def bench_shapes(parts, servo, q, cfg):
    shapes = {
        name: shape.translate((0, 0, cfg["yaw_output_height_mm"]))
        for name, shape in build.pose(parts, servo, q).items()
    }
    shapes["base"] = parts["TB01_base"]
    # These are the same purchased extrusion envelopes exported by build.py;
    # they are included in collisions, not silently removed as fixed fixtures.
    for i, y in enumerate((-45, 45), start=1):
        column = build.box(-75, -55, y - 10, y + 10, 8, 258)
        shapes[f"column_{i}_envelope"] = build.cut_z(column, -65, y, 4.2, z0=0, length=270)
    return shapes


def pose_checks(shapes, threshold):
    rows = []
    exclusions = {
        frozenset(
            ("tibia_yoke", "M3_tip_stud_envelope")
        ): "expected M3 foot stud/drill thread envelope",
        frozenset(
            ("foot_tip", "M3_tip_stud_envelope")
        ): "expected M3 stud/TPU cap press-fit envelope",
    }
    for (na, a), (nb, b) in itertools.combinations(shapes.items(), 2):
        volume, method = common_volume(a, b)
        exclusion = exclusions.get(frozenset((na, nb)))
        rows.append(
            {
                "parts": [na, nb],
                "volume_mm3": volume,
                "method": method,
                "exclusion": exclusion,
                "unexpected_penetration": volume > threshold and exclusion is None,
            }
        )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--neutral-only", action="store_true", help="Only check the current neutral pose"
    )
    parser.add_argument("--threshold-mm3", type=float, default=0.1)
    parser.add_argument("--output", type=Path, default=build.OUT / "cad_validation.json")
    args = parser.parse_args()
    if not 0 < args.threshold_mm3 < 1:
        parser.error("threshold must be positive and below 1 mm3")
    start = time.perf_counter()
    cfg = dict(build.CFG)
    report = {
        "status": "incomplete",
        "started_utc": datetime.now(UTC).isoformat(),
        "physical_validation": False,
        "threshold_mm3": args.threshold_mm3,
        "cadquery_version": cq.__version__,
        "configuration": cfg,
        "source_sha256": source_hashes(),
        "limitations": [
            "Discrete poses only; no continuous swept-volume proof.",
            "Real screws, wires, purchased fixture slot details and physical tolerances are not all modeled.",
            "Servo internal component-to-component intersections are excluded by treating each vendor assembly as one object.",
            "Stock plastic horns are used; installed metal-horn axial datum remains unverified.",
            "Root screw/head/washer sizes are procurement acceptance conditions, not measurements of factory or received hardware.",
            "The 9.5-mm bare boss is a hypothetical insertion probe. Measure incoming shaft/boss after horn/idler removal; full actuator insertion and physical fit are not certified.",
        ],
        "parts": [],
        "servo_datum": None,
        "body_mount_holes": [],
        "root_counterbores": None,
        "insertion_slots": [],
        "poses": [],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    parts, servo = build.make_parts(), build.vendor_servo()
    report["parts"] = part_checks(parts, build.OUT)
    report["servo_datum"] = datum_check(servo)
    report["body_mount_holes"] = hole_checks(parts, cfg)
    report["root_counterbores"] = counterbore_checks(parts, servo, cfg)
    report["insertion_slots"] = insertion_slot_checks(parts, cfg)
    samples = [("neutral", cfg["neutral_deg"])]
    if not args.neutral_only:
        samples.extend(
            (f"limit_corner_{i}", list(q))
            for i, q in enumerate(itertools.product(*cfg["unloaded_limits_deg"]), start=1)
        )
        for name, limit in zip(("yaw_mid_min", "yaw_mid_max"), cfg["unloaded_limits_deg"][0]):
            q = list(cfg["neutral_deg"])
            q[0] = (q[0] + limit) / 2
            samples.append((name, q))
    for name, q in samples:
        pose_start = time.perf_counter()
        shapes = bench_shapes(parts, servo, q, cfg)
        rows = pose_checks(shapes, args.threshold_mm3)
        fixed_heads = root_head_geometry(
            shapes["root_fastener_heads_envelope"], cfg["yaw_output_height_mm"]
        )
        collisions = [row for row in rows if row["unexpected_penetration"]]
        report["poses"].append(
            {
                "name": name,
                "angles_deg": q,
                "pairs": rows,
                "object_count": len(shapes),
                "fixed_root_head_geometry": fixed_heads,
                "unexpected_penetrations": collisions,
                "elapsed_s": time.perf_counter() - pose_start,
            }
        )
        args.output.write_text(json.dumps(report, indent=2) + "\n")
        print(
            json.dumps(
                {
                    "pose": name,
                    "angles_deg": q,
                    "unexpected_penetrations": collisions,
                    "elapsed_s": report["poses"][-1]["elapsed_s"],
                }
            ),
            flush=True,
        )
    report["unexpected_penetration_count"] = sum(
        len(p["unexpected_penetrations"]) for p in report["poses"]
    )
    report["source_sha256_after"] = source_hashes()
    report["sources_unchanged_during_run"] = (
        report["source_sha256"] == report["source_sha256_after"]
    )
    report["passed"] = (
        report["servo_datum"]["passed"]
        and all(row["passed"] for row in report["parts"] + report["body_mount_holes"])
        and report["root_counterbores"]["passed"]
        and all(row["passed"] for row in report["insertion_slots"])
        and all(
            p["object_count"] == 16 and p["fixed_root_head_geometry"]["passed"]
            for p in report["poses"]
        )
        and report["sources_unchanged_during_run"]
        and report["unexpected_penetration_count"] == 0
    )
    report["status"] = "complete"
    report["elapsed_s"] = time.perf_counter() - start
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(
        json.dumps(
            {
                "passed": report["passed"],
                "poses": len(report["poses"]),
                "unexpected_penetration_count": report["unexpected_penetration_count"],
                "elapsed_s": report["elapsed_s"],
                "output": str(args.output),
            }
        ),
        flush=True,
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
