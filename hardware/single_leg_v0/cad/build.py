"""SL0-R1 parameterized prototype CAD. Units mm; vendor solids remain third-party."""

from __future__ import annotations

import json
import math
from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "design.json").read_text())
OUT = ROOT / "generated"


def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


def cylinder(radius, length, origin, direction):
    return cq.Solid.makeCylinder(radius, length, cq.Vector(*origin), cq.Vector(*direction))


def union(*shapes):
    return shapes[0].fuse(*shapes[1:]).clean() if len(shapes) > 1 else shapes[0]


def cut_y(shape, x, z, diameter, y0=-50, length=100):
    return shape.cut(cylinder(diameter / 2, length, (x, y0, z), (0, 1, 0)))


def cut_z(shape, x, y, diameter, z0=-60, length=120):
    return shape.cut(cylinder(diameter / 2, length, (x, y, z0), (0, 0, 1)))


def pcd_y(shape, x=0, z=0, diameter=2.2):
    for dx, dz in ((6, 0), (-6, 0), (0, 6), (0, -6)):
        shape = cut_y(shape, x + dx, z + dz, diameter)
    return cut_y(shape, x, z, 6.2)


def pcd_z(shape, diameter=2.2):
    for x, y in ((6, 0), (-6, 0), (0, 6), (0, -6)):
        shape = cut_z(shape, x, y, diameter)
    return cut_z(shape, 0, 0, 6.2)


def body_cage(x=0, z=0):
    # Case: x[-24.5,9.5], z[-10,10], y[-11.5,11.5].
    # Factory case corner pattern: x -22.5/+7.5, z +/-8, 16 x 30 mm.
    sh = union(
        box(x - 26, x + 12, 11.5, 14.5, z - 13, z + 13),
        box(x - 26, x + 12, -14.5, -11.5, z - 13, z + 13),
        box(x - 26, x + 12, -14.5, 14.5, z + 10.5, z + 13),
        box(x - 26, x + 12, -14.5, 14.5, z - 13, z - 10.5),
    )
    sh = cut_y(sh, x, z, 18)
    # Slide the bare case in from +X after removing horn/idler. This opening
    # clears a measured bare shaft/boss <=9.5 mm, with 0.25 mm radial allowance.
    # Incoming geometry still requires physical verification.
    sh = sh.cut(box(x, x + 12.1, -15, 15, z - 5, z + 5))
    for px in (x - 22.5, x + 7.5):
        for pz in (z - 8, z + 8):
            sh = cut_y(sh, px, pz, 2.2)
    # JST plug exits through the two narrow case sides: 14 x 13 mm windows.
    for a, b in ((9, 16), (-16, -9)):
        sh = sh.cut(box(x - 16, x - 2, -10, 3, z + a, z + b))
    return sh.clean()


def make_parts():
    c, f, t = CFG["coxa_mm"], CFG["femur_mm"], CFG["tibia_mm"]
    hz = CFG["hip_z_from_yaw_output_mm"]
    # PA12 root carrier, driven on both sides of the yaw servo.
    top = union(
        cylinder(8.5, 2, (0, 0, 2), (0, 0, 1)),
        box(0, c + 12, -6, 6, 2, 4),
        box(c - 26, c + 12, -14.5, 14.5, 0, 4),
    )
    bottom = union(
        cylinder(8.5, 2, (0, 0, -33), (0, 0, 1)),
        box(0, c + 12, -6, 6, -33, -31),
        box(c - 26, c + 12, -14.5, 14.5, -33, -29),
    )
    yaw = union(
        pcd_z(top),
        pcd_z(bottom),
        body_cage(c, hz),
        box(c - 26, c + 12, -14.5, 14.5, -3, 2),
        box(c - 26, c + 12, -14.5, 14.5, -31, -26),
    )
    # Cut the motor pocket after the bridging unions. Keep upper/lower 0.5-mm gaps.
    yaw = yaw.cut(box(c - 24.75, c + 9.75, -11.5, 11.5, hz - 10.25, hz + 10.25)).clean()
    yaw = yaw.cut(box(c - 16, c - 2, -10, 3, -35, 6)).clean()
    # Two-sided femur yoke, 2-mm sheets with necks into the knee case cage.
    femur_parts = []
    for sign in (-1, 1):
        y0, y1 = (16.5, 18.5) if sign == 1 else (-18.5, -16.5)
        cheek = union(cylinder(8.5, 2, (0, y0, 0), (0, 1, 0)), box(0, f - 24, y0, y1, -6, 6))
        cheek = pcd_y(cheek)
        bridge_y = (11.5, 18.5) if sign == 1 else (-18.5, -11.5)
        femur_parts += [cheek, box(f - 27, f - 24, *bridge_y, -6, 6)]
    femur = union(*femur_parts, body_cage(f, 0)).clean()
    tibia_parts = []
    for y0, y1 in ((16.5, 18.5), (-18.5, -16.5)):
        cheek = union(cylinder(8.5, 2, (0, y0, 0), (0, 1, 0)), box(0, 42, y0, y1, -5, 5))
        tibia_parts.append(pcd_y(cheek))
    tibia = union(*tibia_parts, box(39, 44, -18.5, 18.5, -5, 5), box(42, t - 4, -4, 4, -4, 4))
    # A replaceable M3-stud silicone tip. Thread is represented by its drill envelope.
    tibia = tibia.cut(cylinder(1.25, 10, (t - 12, 0, 0), (1, 0, 0))).clean()
    foot = cq.Solid.makeSphere(4, cq.Vector(t, 0, 0), angleDegrees1=-90)
    foot = union(foot, cylinder(4, 4, (t - 4, 0, 0), (1, 0, 0)))
    foot = foot.cut(cylinder(1.4, 4, (t - 4, 0, 0), (1, 0, 0))).clean()
    mount = union(box(-85, 10.5, -18, 18, -30, -26), box(-85, -45, -60, 60, -30, -26))
    mount = cut_z(mount, 0, 0, 18)
    for x in (-22.5, 7.5):
        for y in (-8, 8):
            mount = cut_z(mount, x, y, 2.2)
            # M2x6 TAP + 0.5-mm washer; head <=1.5 high and <=4.2 OD.
            mount = cut_z(mount, x, y, 4.4, z0=-30, length=2)
    for y in (-45, 45):
        mount = cut_z(mount, -65, y, 5.5)
    base = box(-160, 140, -120, 120, 0, 8)
    for y in (-45, 45):
        base = cut_z(base, -65, y, 5.5, z0=-1, length=10)
    for x in (-140, 120):
        for y in (-100, 100):
            base = cut_z(base, x, y, 6.5, z0=-1, length=10)
    # Slotted instrument subplate: independent XY/Z fixture is a purchased item.
    for x in (50, 85, 120):
        for y in (-70, 70):
            base = cut_z(base, x, y, 5.5, z0=-1, length=10)
    return {
        "SL01_root_mount": mount.clean(),
        "SL02_yaw_carrier": yaw,
        "SL03_femur_yoke": femur,
        "SL04_tibia_yoke": tibia,
        "SL05_tip_cap": foot,
        "TB01_base": base.clean(),
    }


def vendor_servo():
    raw = cq.importers.importStep(str(ROOT / "vendor/x330_cad.step")).val()
    # Official assembled stock horn face at Z=6.5; body long axis Y.
    return raw.rotate((0, 0, 0), (0, 0, 1), -90).translate((0, 0, -6.5))


def rot_y(s, deg):
    # Kinematic positive angle raises a point on +X, hence negative CAD Y rotation.
    return s.rotate((0, 0, 0), (0, 1, 0), -deg)


def driven_servo(s, angle):
    # Manufacturer solid ordering verified in vendor/ and checked by check_cad.py.
    solids = s.Solids()
    for i in (3, 9, 10, 11, 12):
        solids[i] = solids[i].rotate((0, 0, 0), (0, 0, 1), angle)
    return cq.Compound.makeCompound(solids)


def shims():
    pieces = []
    for x, z in ((6, 0), (-6, 0), (0, 6), (0, -6)):
        for y in (-16.5, 14.5):
            pieces.append(
                cylinder(1.75, 2, (x, y, z), (0, 1, 0)).cut(cylinder(1.1, 2, (x, y, z), (0, 1, 0)))
            )
    return cq.Compound.makeCompound(pieces)


def pitch_servo(s):
    return s.rotate((0, 0, 0), (1, 0, 0), -90).translate((0, 14.5, 0))


def pose(parts, servo, q=None):
    yaw, hip, knee = q or CFG["neutral_deg"]
    c, f = CFG["coxa_mm"], CFG["femur_mm"]
    hz = CFG["hip_z_from_yaw_output_mm"]
    h = math.radians(hip)
    kp = (c + f * math.cos(h), 0, hz + f * math.sin(h))
    shapes = {
        "servo_yaw": driven_servo(servo, yaw),
        "root_mount": parts["SL01_root_mount"],
        "root_fastener_heads_envelope": cq.Compound.makeCompound(
            [cylinder(2.1, 2, (x, y, -30), (0, 0, 1)) for x in (-22.5, 7.5) for y in (-8, 8)]
        ),
        "yaw_carrier": parts["SL02_yaw_carrier"],
        "servo_hip": pitch_servo(driven_servo(servo, -hip)).translate((c, 0, hz)),
        "femur_yoke": rot_y(parts["SL03_femur_yoke"], hip).translate((c, 0, hz)),
        "servo_knee": rot_y(pitch_servo(driven_servo(servo, -knee)), hip).translate(kp),
        "tibia_yoke": rot_y(parts["SL04_tibia_yoke"], hip + knee).translate(kp),
        "foot_tip": rot_y(parts["SL05_tip_cap"], hip + knee).translate(kp),
        "M3_tip_stud_envelope": rot_y(
            cylinder(1.5, 10, (CFG["tibia_mm"] - 10, 0, 0), (1, 0, 0)), hip + knee
        ).translate(kp),
    }
    shim = shims()
    shapes["hip_shims"] = rot_y(shim, hip).translate((c, 0, hz))
    shapes["knee_shims"] = rot_y(shim, hip + knee).translate(kp)
    shapes["yaw_shims"] = shim.translate((0, -14.5, 0)).rotate((0, 0, 0), (1, 0, 0), 90)
    # Case housings fixed in their parent links. Rotating horns are axisymmetric
    # for envelope checking; the vendor screw clocking is reference only.
    for n, shape in shapes.items():
        if n not in ("servo_yaw", "root_mount", "root_fastener_heads_envelope"):
            shapes[n] = shape.rotate((0, 0, 0), (0, 0, 1), yaw)
    return shapes


COLORS = {
    "shim": (0.82, 0.72, 0.42),
    "servo": (0.19, 0.22, 0.27),
    "root": (0.52, 0.58, 0.62),
    "yaw": (0.14, 0.50, 0.66),
    "femur": (0.13, 0.62, 0.60),
    "tibia": (0.92, 0.57, 0.20),
    "foot": (0.15, 0.17, 0.20),
    "base": (0.75, 0.79, 0.82),
    "column": (0.6, 0.64, 0.68),
}


def color_for(n):
    return next((c for key, c in COLORS.items() if key in n), (0.55, 0.55, 0.55))


def to_assembly(shapes, name):
    asm = cq.Assembly(name=name)
    for n, s in shapes.items():
        asm.add(s, name=n, color=cq.Color(*color_for(n)))
    return asm


def report_and_export():
    OUT.mkdir(exist_ok=True)
    parts = make_parts()
    servo = vendor_servo()
    shapes = pose(parts, servo)
    records = {}
    for n, s in parts.items():
        if not s.isValid():
            raise ValueError(f"Invalid CAD shape: {n}")
        b = s.BoundingBox()
        records[n] = {
            "solid_count": len(s.Solids()),
            "volume_mm3": s.Volume(),
            "bounds_mm": [b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax],
            "dimensions_mm": [b.xlen, b.ylen, b.zlen],
        }
        cq.exporters.export(s, str(OUT / (n + ".step")))
        cq.exporters.export(s, str(OUT / (n + ".stl")), tolerance=0.08, angularTolerance=0.15)
    to_assembly(shapes, "SL0-R1_single_leg").save(str(OUT / "single_leg_assembly.step"))
    bench = {n: s.translate((0, 0, CFG["yaw_output_height_mm"])) for n, s in shapes.items()}
    bench["base"] = parts["TB01_base"]
    for i, y in enumerate((-45, 45)):
        # Commercial 2020 extrusion envelope with explicit axial bore. Slot profile
        # is not reverse engineered; must order end-tapped M5 and matching brackets.
        column = box(-75, -55, y - 10, y + 10, 8, 258)
        column = cut_z(column, -65, y, 4.2, z0=0, length=270)
        bench[f"column_{i + 1}_envelope"] = column
    to_assembly(bench, "SL0-R1_bench").save(str(OUT / "test_bench_assembly.step"))
    (OUT / "parts_manifest.json").write_text(json.dumps(records, indent=2) + "\n")
    # Renderer receives tessellated exact B-rep geometry, no generated illustration.
    meshes = {}
    for view, objs in [("leg", shapes), ("bench", bench)]:
        meshes[view] = {}
        for n, s in objs.items():
            verts, tris = s.tessellate(0.20, 0.2)
            meshes[view][n] = {
                "vertices": [[v.x, v.y, v.z] for v in verts],
                "triangles": tris,
                "color": color_for(n),
            }
    (OUT / "preview_meshes.json").write_text(json.dumps(meshes, separators=(",", ":")))
    print(
        json.dumps(
            {
                "parts": len(parts),
                "vendor_solids": len(servo.Solids()),
                "outputs": str(OUT),
                "status": "CAD generated; physical validation false",
            },
            indent=2,
        )
    )
    return parts, servo, shapes


if __name__ == "__main__":
    report_and_export()
