"""SL0-P1 printable prototype; R1 geometry and files remain unchanged.

STEP files retain engineering coordinates. Individual STLs are rotated into the
documented print orientation and translated onto Z=0, in millimetres. No slicer
profile or physical load rating is inferred from successful CAD generation.
"""

from __future__ import annotations

import hashlib
import json
import math
from functools import lru_cache

import build
import cadquery as cq

OUT = build.ROOT / "generated" / "printed"
REVISION = "SL0-P1"
BUILD_VOLUME_MM = [220, 220, 250]
CAGE_CLEARANCE_PER_SIDE_MM = 0.25
LEG_NAMES = {
    "SL02_yaw_carrier": "SL02P_yaw_carrier",
    "SL03_femur_yoke": "SL03P_femur_yoke",
    "SL04_tibia_yoke": "SL04P_tibia_yoke",
    "SL05_tip_cap": "SL05P_tip_cap",
}


def print_pose(shape, rotation_deg):
    for axis, angle in zip(((1, 0, 0), (0, 1, 0), (0, 0, 1)), rotation_deg):
        shape = shape.rotate((0, 0, 0), axis, angle)
    bounds = shape.BoundingBox()
    return shape.translate((-bounds.xmin, -bounds.ymin, -bounds.zmin))


@lru_cache(maxsize=1)
def make_leg_parts():
    reference_parts = build.make_parts()
    parts = {new: reference_parts[old] for old, new in LEG_NAMES.items()}
    for name, x, z in (
        ("SL02P_yaw_carrier", build.CFG["coxa_mm"], build.CFG["hip_z_from_yaw_output_mm"]),
        ("SL03P_femur_yoke", build.CFG["femur_mm"], 0),
    ):
        # Only enlarge the case pocket; do not scale horn geometry or joint axes.
        half_width = 11.5 + CAGE_CLEARANCE_PER_SIDE_MM
        pocket = build.box(x - 24.75, x + 9.75, -half_width, half_width, z - 10.25, z + 10.25)
        parts[name] = parts[name].cut(pocket).clean()
    # Rigid PETG trial cap: axial cylinder + chamfer, not a TPU press fit.
    # This also avoids the degenerate sphere-pole triangles in the R1 STL.
    t = build.CFG["tibia_mm"]
    cap = build.union(
        build.cylinder(4, 6, (t - 4, 0, 0), (1, 0, 0)),
        cq.Solid.makeCone(4, 2, 2, cq.Vector(t + 2, 0, 0), cq.Vector(1, 0, 0)),
    )
    parts["SL05P_tip_cap"] = cap.cut(build.cylinder(1.25, 4.5, (t - 4, 0, 0), (1, 0, 0))).clean()
    return parts


def case_fit_coupon():
    """Three open gauges, left to right 23.3/23.5/23.7 mm; not an actuator mount."""
    pieces = [build.box(0, 130, 0, 34, 0, 3)]
    for i, gap in enumerate((23.3, 23.5, 23.7)):
        x = 5 + 42 * i
        pieces.extend((build.box(x, x + 36, 2, 4.5, 3, 12),
                       build.box(x, x + 36, 4.5 + gap, 7 + gap, 3, 12)))
        # One/two/three shallow circular marks identify the station without fonts.
        for j in range(i + 1):
            pieces.append(build.cylinder(0.8, 0.8, (x + 3 + 3 * j, 32, 3), (0, 0, 1)))
    return build.union(*pieces)


def make_parts():
    import printed_fixture as fixture

    return {**fixture.make_fixture_parts(), **make_leg_parts(),
            "CP01_case_fit_coupon": case_fit_coupon()}


def legacy_parts(parts):
    return {"SL01_root_mount": parts["SL01P_root_mount"],
            **{old: parts[new] for old, new in LEG_NAMES.items()}}


def bench_shapes(parts, servo, q=None):
    import printed_fixture as fixture

    shapes = {
        name: shape.translate((0, 0, fixture.YAW_HEIGHT))
        for name, shape in build.pose(legacy_parts(parts), servo, q).items()
    }
    shapes.update(fixture.fixture_instances(parts))
    shapes.update(fixture.hardware_envelopes())
    yaw, hip, _ = q or build.CFG["neutral_deg"]
    c, f, hz = build.CFG["coxa_mm"], build.CFG["femur_mm"], build.CFG["hip_z_from_yaw_output_mm"]
    packing = cq.Compound.makeCompound([
        build.cylinder(1.75, 0.25, (x, y, z), (0, 1, 0)).cut(
            build.cylinder(1.1, 0.25, (x, y, z), (0, 1, 0)))
        for x in (-22.5, 7.5) for z in (-8, 8) for y in (-11.75, 11.5)
    ])
    h = math.radians(hip)
    knee_origin = (c + f * math.cos(h), 0, hz + f * math.sin(h))
    for name, item in (
        ("hip_case_packing_shims", packing.translate((c, 0, hz))),
        ("knee_case_packing_shims", build.rot_y(packing, hip).translate(knee_origin)),
    ):
        shapes[name] = item.rotate((0, 0, 0), (0, 0, 1), yaw).translate((0, 0, fixture.YAW_HEIGHT))
    return shapes


def metadata():
    import printed_fixture as fixture

    return {
        **fixture.PRINT_METADATA,
        "CP01_case_fit_coupon": {
            "quantity": 1, "material": "Same material/process as the cage", "print_rotation_deg": [0, 0, 0],
            "support_notes": "No supports. 1/2/3 dots identify 23.3/23.5/23.7-mm gaps. Gauge only, not part of assembly.",
        },
        "SL02P_yaw_carrier": {
            "quantity": 1, "material": "PETG", "print_rotation_deg": [0, 0, 0],
            "support_notes": "Supports required for upper arm and case bridges; manually keep supports removable through front/side openings. Fit and suspended-motion trial only.",
        },
        "SL03P_femur_yoke": {
            "quantity": 1, "material": "PETG", "print_rotation_deg": [90, 0, 0],
            "support_notes": "One outer cheek on bed. Support upper cheek/cage; remove through open cage. Fit packing at case screw positions; do not bend cheeks using screws.",
        },
        "SL04P_tibia_yoke": {
            "quantity": 1, "material": "PETG", "print_rotation_deg": [90, 0, 0],
            "support_notes": "One outer cheek on bed. Support the upper cheek and distal shank. Tap 2.5-mm pilot for M3 after printing; verify retention on a sample.",
        },
        "SL05P_tip_cap": {
            "quantity": 1, "material": "PETG rigid trial cap", "print_rotation_deg": [0, -90, 0],
            "support_notes": "Blind-hole opening on bed; inspect first-layer closure. Tap 2.5x4.5-mm blind pilot M3 with bottoming tap; stud entry 4mm. No compliant contact or traction claim.",
        },
    }


def source_hashes():
    names = ["cad/build.py", "cad/build_printed.py", "cad/printed_fixture.py",
             "cad/check_cad.py", "cad/check_printed.py", "cad/stl_audit.py", "design.json"]
    return {name: hashlib.sha256((build.ROOT / name).read_bytes()).hexdigest() for name in names}


def export_all():
    import printed_fixture as fixture

    OUT.mkdir(parents=True, exist_ok=True)
    parts, records = make_parts(), {}
    info = metadata()
    for name, shape in parts.items():
        if not shape.isValid() or len(shape.Solids()) != 1:
            raise ValueError(f"Invalid or multi-solid print part: {name}")
        print_shape = print_pose(shape, info[name]["print_rotation_deg"])
        b = print_shape.BoundingBox()
        dims = [b.xlen, b.ylen, b.zlen]
        if any(size > limit - 1 for size, limit in zip(dims, BUILD_VOLUME_MM)):
            raise ValueError(f"Part {name} exceeds build envelope: {dims}")
        step_path, stl_path = OUT / f"{name}.step", OUT / f"{name}.stl"
        cq.exporters.export(shape, str(step_path))
        cq.exporters.export(print_shape, str(stl_path), tolerance=0.04, angularTolerance=0.1)
        records[name] = {
            **info[name], "solid_count": len(shape.Solids()), "volume_mm3": shape.Volume(),
            "print_dimensions_mm": dims, "step_coordinate_system": "engineering/assembly",
            "stl_coordinate_system": "print orientation, bounding-box minimum XYZ = 0; mm",
            "step_sha256": hashlib.sha256(step_path.read_bytes()).hexdigest(),
            "stl_sha256": hashlib.sha256(stl_path.read_bytes()).hexdigest(),
        }
    # This frame contains only project-authored geometry and can be distributed.
    frame = fixture.fixture_instances(parts)
    frame["root_mount"] = parts["SL01P_root_mount"].translate((0, 0, fixture.YAW_HEIGHT))
    frame.update(fixture.hardware_envelopes())
    build.to_assembly(frame, "SL0-P1_printed_frame").save(str(OUT / "printed_frame.step"))
    # Manufacturer reference geometry stays local, as in R1.
    servo = build.vendor_servo()
    bench = bench_shapes(parts, servo)
    build.to_assembly(bench, "SL0-P1_test_bench").save(str(OUT / "test_bench_assembly.step"))
    leg_names = set(build.pose(legacy_parts(parts), servo)) | {
        "hip_case_packing_shims", "knee_case_packing_shims"
    }
    leg = {name: shape.translate((0, 0, -fixture.YAW_HEIGHT))
           for name, shape in bench.items() if name in leg_names}
    build.to_assembly(leg, "SL0-P1_single_leg").save(str(OUT / "single_leg_assembly.step"))
    manifest = {
        "revision": REVISION, "physical_validation": False, "units": "mm",
        "build_volume_mm": BUILD_VOLUME_MM, "yaw_output_height_mm": fixture.YAW_HEIGHT,
        "cage_clearance_per_side_mm": CAGE_CLEARANCE_PER_SIDE_MM,
        "frame_step_sha256": hashlib.sha256((OUT / "printed_frame.step").read_bytes()).hexdigest(),
        "source_sha256": source_hashes(), "parts": records,
    }
    (OUT / "print_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"revision": REVISION, "parts": len(parts),
                      "printed_piece_count": sum(v["quantity"] for v in info.values()),
                      "output": "hardware/single_leg_v0/generated/printed"}))
    return parts, frame, bench


if __name__ == "__main__":
    export_all()
