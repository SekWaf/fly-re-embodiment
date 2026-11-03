"""SL0-P1 printable fixture, millimetres; independent of the original SL0-R1.

设计说明（供装配/打印文档引用）：
* 两脚座的柱根和后梁连接座局部厚 18 mm，底面 Ø18×8 工具口开放；
  Ø18 是允许的套筒外径包络，实物工具应小于 18 mm，并留打印余量。
* 两根柱各由两段 116 mm 构成：接面世界 Z=18/134/250；每个接面
  两个 Ø5×8 打印定位销，配 Ø5.4、深 4.3 盲孔。共 12 销，先做配合小样。
* 两根 M5×280 钢牙杆位于 (-65, ±45)，底端 Z=1、顶端 Z=281。
  每杆下垫片 Z=7..8/螺母 Z=3..7，上垫片 Z=266..267/螺母 Z=267..271；
  余下 10 mm 顶部外露可另加保护帽。上螺母使用开口/贯通扳手或能容纳
  螺母加外露杆的深套筒（从螺母底至杆顶至少 14 mm 内部净深）；仅验证
  工具外径不代表普通短套筒可用。底部紧固件不突出桌面。
* 后横梁世界 Z=18..25，孔心 (-115, ±45)，两颗 M5×25 内六角螺栓
  头下 Z=26、末端 Z=1；上垫片 Z=25..26，下垫片/螺母同脚座底部。
  总计 M5 牙杆 2、M5×25 螺栓 2、M5 螺母 6、M5 大垫片 8。
  垫片模型 OD15/ID5.5/厚1，螺母 AF8/厚4，采购实件须符合此包络。
* 框架结构全部打印，但紧固件是钢件，不能称为全塑料结构。无金属型材。
  先将底部螺母/垫片放入开放工具口，穿杆后叠装销/柱/根座，再锁紧；
  须侧放框架或抬离桌面操作底部工具口。装好后用脚端孔或端部夹紧桌面。
* 刚性件使用 PETG FDM，PLA 只用于尺寸/配合样件；没有承载/疲劳/蠕变验证。
  P1 根座前缘 X=12、中心孔 Ø17；前侧 Ø4.4 沉孔至前缘材料宽 2.3 mm。
  原厂 CAD 的后 idler 在根座厚度内最大 Ø16，名义径向间隙 0.5 mm。
  前侧沉孔内缘至中心孔只剩约 0.266 mm，故在 Z=-30..-28 沉孔深度内
  加宽 1.5 mm 的径向开放卸料槽，不把薄片作为可打印承力壁。
  Z=-28..-26 的 2 mm 承压底保持完整；Ø2.2 螺钉孔至中心孔名义韧带
  约 1.366 mm，仍未承载验证。M2x6 TAP + 0.5 mm 垫片规格保持不变。
  不能沿用铝件强度结论，不能把有限 CAD 干涉检查当成实物安全放行。

Parts are manufacturing shapes, each a single solid. ``fixture_instances``
places only printable frame components in world coordinates. The root stays
in the original leg coordinate frame and must replace SL01_root_mount before
calling build.pose and translating the complete leg by YAW_HEIGHT. Purchased
hardware is available separately as non-threaded geometric envelopes.
"""

from __future__ import annotations

import math

import build
import cadquery as cq

CFG = {
    "revision": "SL0-P1",
    "units": "mm",
    "column_x_mm": -65.0,
    "column_y_mm": [-45.0, 45.0],
    "foot_top_mm": 18.0,
    "foot_plate_mm": 10.0,
    "column_segment_mm": 116.0,
    "column_width_mm": 30.0,
    "root_bottom_local_mm": -42.0,
    "root_top_local_mm": -26.0,
    "root_bottom_world_mm": 250.0,
    "root_front_x_mm": 12.0,
    "root_center_clearance_diameter_mm": 17.0,
    "root_counterbore_diameter_mm": 4.4,
    "root_counterbore_depth_mm": 2.0,
    "root_relief_slot_width_mm": 1.5,
    "rear_beam_x_mm": -115.0,
    "rear_beam_bottom_mm": 18.0,
    "rear_beam_thickness_mm": 7.0,
    "m5_clearance_mm": 5.5,
    "bottom_tool_diameter_mm": 18.0,
    "bottom_tool_depth_mm": 8.0,
    "pin_diameter_mm": 5.0,
    "pin_length_mm": 8.0,
    "pin_hole_diameter_mm": 5.4,
    "pin_hole_depth_mm": 4.3,
    "pin_offset_x_mm": 9.0,
    "rod_length_mm": 280.0,
    "rod_bottom_mm": 1.0,
    "clamp_hole_diameter_mm": 6.5,
    "clamp_hole_x_mm": [-135.0, 35.0],
    "physical_validation": False,
}

YAW_HEIGHT = CFG["root_bottom_world_mm"] - CFG["root_bottom_local_mm"]

PRINT_METADATA = {
    "SL01P_root_mount": {
        "quantity": 1,
        "material": "PETG FDM; PLA dimensional-fit prototype only",
        "print_rotation_deg": [180, 0, 0],
        "support_notes": (
            "Place the common servo/beam top face (local Z=-26) on the bed after "
            "rotation and bounding-box recentering. Rear ribs face upward. "
            "Centre aperture is 17mm and the front edge is X=12mm. Front "
            "counterbores open inward through 1.5mm relief slots only within "
            "their 2mm depth; do not fill these intentional slots in the slicer. "
            "The remaining 2mm bearing floor and 1.366mm hole ligament need a fit sample. "
            "Retained M2x6 TAP + 0.5mm washers still require physical fit verification."
        ),
    },
    "TB01P_foot": {
        "quantity": 2,
        "material": "PETG FDM; PLA dimensional-fit prototype only",
        "print_rotation_deg": [0, 0, 0],
        "support_notes": (
            "Bottom on bed; removable support may be needed in open underside "
            "tool pockets. Remove every support before inserting washers/nuts. "
            "200mm length + 5mm brim each end = 210mm; check actual slicer usable bed."
        ),
    },
    "TB02P_column_segment": {
        "quantity": 4,
        "material": "PETG FDM; PLA dimensional-fit prototype only",
        "print_rotation_deg": [0, 90, 0],
        "support_notes": (
            "Print on a 116x30 side face after rotation/recentering. "
            "Clean the 5.5mm axial hole and both sets of blind pin holes. "
            "Horizontal bore quality and layer strength require a sample; "
            "the orientation is a starting proposal, not a validated strength setting."
        ),
    },
    "TB03P_rear_beam": {
        "quantity": 1,
        "material": "PETG FDM; PLA dimensional-fit prototype only",
        "print_rotation_deg": [0, 0, 0],
        "support_notes": "Place the broad 20x134 face on bed; drill/clear both M5 holes.",
    },
    "TB04P_alignment_pin": {
        "quantity": 12,
        "material": "PETG FDM; PLA dimensional-fit prototype only",
        "print_rotation_deg": [0, 0, 0],
        "support_notes": (
            "Print vertically with a removable brim. Trial the nominal 0.4mm "
            "diametral socket clearance first; pins must insert without splitting."
        ),
    },
}


def _hole_z(shape, x, y, diameter, z, depth):
    return build.cut_z(shape, x, y, diameter, z0=z, length=depth)


def _pin_holes(shape, y, z):
    for dx in (-CFG["pin_offset_x_mm"], CFG["pin_offset_x_mm"]):
        shape = _hole_z(
            shape, CFG["column_x_mm"] + dx, y,
            CFG["pin_hole_diameter_mm"], z, CFG["pin_hole_depth_mm"],
        )
    return shape


def _root_mount():
    # P1 keeps the measured mounting pattern, plate Z levels and screw stack,
    # but strengthens the printable front margin independently of R1.
    root = build.union(
        build.box(-85, CFG["root_front_x_mm"], -18, 18, -30, -26),
        build.box(-85, -35, -60, 60, -42, -26),
    )
    root = _hole_z(root, 0, 0, CFG["root_center_clearance_diameter_mm"], -31, 6)
    for x in (-22.5, 7.5):
        for y in (-8.0, 8.0):
            root = _hole_z(root, x, y, 2.2, -31, 6)
            root = _hole_z(root, x, y, CFG["root_counterbore_diameter_mm"], -30,
                           CFG["root_counterbore_depth_mm"])
            if x > 0:
                # Remove only the thin lower-depth web between these two bores.
                # Each end overlaps its aperture; the upper bearing floor stays.
                radius = CFG["root_center_clearance_diameter_mm"] / 2
                end = math.hypot(x, y) - CFG["root_counterbore_diameter_mm"] / 2 + 0.30
                half_width = CFG["root_relief_slot_width_mm"] / 2
                relief = build.box(radius - 0.25, end, -half_width, half_width,
                                   -30, -30 + CFG["root_counterbore_depth_mm"])
                relief = relief.rotate((0, 0, 0), (0, 0, 1), math.degrees(math.atan2(y, x)))
                root = root.cut(relief)
    for y in (-18.0, 14.0):
        profile = cq.Wire.makePolygon(
            [cq.Vector(-45, y, -42), cq.Vector(-45, y, -30), cq.Vector(-27, y, -30)],
            close=True,
        )
        root = root.fuse(cq.Solid.extrudeLinear(profile, [], cq.Vector(0, 4, 0)))
    for y in CFG["column_y_mm"]:
        root = _hole_z(root, -65, y, CFG["m5_clearance_mm"], -43, 18)
        root = _pin_holes(root, y, CFG["root_bottom_local_mm"])
    return root.clean()


def _foot():
    foot = build.box(-145, 55, -22, 22, 0, CFG["foot_plate_mm"])
    for x in (CFG["column_x_mm"], CFG["rear_beam_x_mm"]):
        foot = foot.fuse(build.box(x - 15, x + 15, -15, 15, 10, 18))
        foot = _hole_z(foot, x, 0, CFG["m5_clearance_mm"], -1, 20)
        foot = _hole_z(foot, x, 0, CFG["bottom_tool_diameter_mm"], 0, 8)
    for x in CFG["clamp_hole_x_mm"]:
        foot = _hole_z(foot, x, 0, CFG["clamp_hole_diameter_mm"], -1, 12)
    foot = _pin_holes(foot, 0, CFG["foot_top_mm"] - CFG["pin_hole_depth_mm"])
    return foot.clean()


def _column():
    x = CFG["column_x_mm"]
    half = CFG["column_width_mm"] / 2
    length = CFG["column_segment_mm"]
    column = build.box(x - half, x + half, -half, half, 0, length)
    column = _hole_z(column, x, 0, CFG["m5_clearance_mm"], -1, length + 2)
    column = _pin_holes(column, 0, 0)
    column = _pin_holes(column, 0, length - CFG["pin_hole_depth_mm"])
    return column.clean()


def make_fixture_parts() -> dict[str, cq.Shape]:
    """Return five unique printable designs; metadata supplies copy counts."""
    beam = build.box(-125, -105, -67, 67, 0, CFG["rear_beam_thickness_mm"])
    for y in CFG["column_y_mm"]:
        beam = _hole_z(beam, CFG["rear_beam_x_mm"], y, CFG["m5_clearance_mm"], -1, 9)
    return {
        "SL01P_root_mount": _root_mount(),
        "TB01P_foot": _foot(),
        "TB02P_column_segment": _column(),
        "TB03P_rear_beam": beam.clean(),
        "TB04P_alignment_pin": build.cylinder(2.5, 8, (0, 0, -4), (0, 0, 1)),
    }


def fixture_instances(parts: dict[str, cq.Shape]) -> dict[str, cq.Shape]:
    """Return the 19 printable frame instances, excluding the separate root."""
    shapes = {
        "printed_rear_beam": parts["TB03P_rear_beam"].translate((0, 0, CFG["rear_beam_bottom_mm"]))
    }
    bottom = CFG["foot_top_mm"]
    segment = CFG["column_segment_mm"]
    for side, y in enumerate(CFG["column_y_mm"], start=1):
        shapes[f"printed_foot_{side}"] = parts["TB01P_foot"].translate((0, y, 0))
        for level, z in enumerate((bottom, bottom + segment), start=1):
            shapes[f"printed_column_{side}_{level}"] = parts["TB02P_column_segment"].translate((0, y, z))
        for joint, z in enumerate((bottom, bottom + segment, bottom + 2 * segment), start=1):
            for pin, dx in enumerate((-9.0, 9.0), start=1):
                shapes[f"printed_pin_{side}_{joint}_{pin}"] = parts["TB04P_alignment_pin"].translate(
                    (CFG["column_x_mm"] + dx, y, z)
                )
    return shapes


def _washer(x, y, z):
    return build.cylinder(7.5, 1, (x, y, z), (0, 0, 1)).cut(
        build.cylinder(2.75, 1, (x, y, z), (0, 0, 1))
    ).clean()


def _nut(x, y, z):
    nut = cq.Workplane("XY").polygon(6, 16 / math.sqrt(3)).extrude(4).val()
    return nut.cut(build.cylinder(2.5, 4, (0, 0, 0), (0, 0, 1))).translate((x, y, z)).clean()


def hardware_envelopes() -> dict[str, cq.Shape]:
    """Purchased M5 hardware only; envelopes have no real thread or driver recess."""
    shapes = {}
    root_top = YAW_HEIGHT + CFG["root_top_local_mm"]
    for side, y in enumerate(CFG["column_y_mm"], start=1):
        x = CFG["column_x_mm"]
        shapes[f"M5_rod_{side}_envelope"] = build.cylinder(2.5, 280, (x, y, 1), (0, 0, 1))
        shapes[f"M5_rod_bottom_washer_{side}"] = _washer(x, y, 7)
        shapes[f"M5_rod_bottom_nut_{side}"] = _nut(x, y, 3)
        shapes[f"M5_rod_top_washer_{side}"] = _washer(x, y, root_top)
        shapes[f"M5_rod_top_nut_{side}"] = _nut(x, y, root_top + 1)
        x = CFG["rear_beam_x_mm"]
        shapes[f"M5x25_beam_bolt_{side}_envelope"] = build.union(
            build.cylinder(2.5, 25, (x, y, 1), (0, 0, 1)),
            build.cylinder(4.25, 5, (x, y, 26), (0, 0, 1)),
        )
        shapes[f"M5_beam_top_washer_{side}"] = _washer(x, y, 25)
        shapes[f"M5_beam_bottom_washer_{side}"] = _washer(x, y, 7)
        shapes[f"M5_beam_bottom_nut_{side}"] = _nut(x, y, 3)
    return shapes
