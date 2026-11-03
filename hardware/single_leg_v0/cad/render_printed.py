"""Review images from exact P1 geometry; no illustrative/generated geometry."""

import matplotlib

matplotlib.use("Agg")
import build
import build_printed as printed
import matplotlib.pyplot as plt
import numpy as np
import printed_fixture as fixture
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


def draw_scene(ax, shapes, elev=18, azim=-62):
    points, all_faces, all_colors = [], [], []
    for name, shape in shapes.items():
        # Omit buried long rods from this illustration: Matplotlib's painter
        # sorting can draw a spanning rod through opaque segmented columns.
        # STEP and collision checking retain their complete geometry.
        if name.startswith("M5_rod_") and name.endswith("_envelope"):
            continue
        vertices, triangles = shape.tessellate(0.3, 0.25)
        v = np.array([[p.x, p.y, p.z] for p in vertices])
        faces = v[np.asarray(triangles)]
        points.append(v)
        color = (0.22, 0.52, 0.63)
        if "pin" in name:
            color = (0.85, 0.60, 0.23)
        elif "M5" in name:
            color = (0.52, 0.55, 0.58)
        elif "servo" in name:
            color = (0.25, 0.28, 0.32)
        elif name == "foot_tip":
            color = (0.25, 0.25, 0.27)
        normals = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
        light = np.array([0.3, -0.5, 0.8])
        light /= np.linalg.norm(light)
        brightness = 0.5 + 0.48 * np.abs(normals @ light)
        all_faces.append(faces)
        all_colors.append(np.array(color)[None, :] * brightness[:, None])
    # A single collection sorts triangles across objects; separate collections
    # can incorrectly draw a complete steel rod in front of its opaque column.
    ax.add_collection3d(Poly3DCollection(np.concatenate(all_faces), facecolors=np.concatenate(all_colors),
                                        linewidths=0, rasterized=True))
    pts = np.concatenate(points)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    span = np.maximum(hi - lo, 10)
    pad = span * 0.08 + 2
    for setter, a, b, p in zip((ax.set_xlim, ax.set_ylim, ax.set_zlim), lo, hi, pad):
        setter(a - p, b + p)
    ax.set_box_aspect(span + 2 * pad)
    ax.set_proj_type("ortho")
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()


def main():
    plt.rcParams["font.family"] = "DejaVu Sans"
    parts = printed.make_parts()
    frame = fixture.fixture_instances(parts)
    frame["root_mount"] = parts["SL01P_root_mount"].translate((0, 0, fixture.YAW_HEIGHT))
    frame.update(fixture.hardware_envelopes())
    bench = printed.bench_shapes(parts, build.vendor_servo())
    for filename, title, shapes in (
        ("printed_frame_preview.png", "PRINTED SINGLE-LEG FRAME", frame),
        ("bench_preview.png", "PRINTED FRAME + SINGLE LEG", bench),
    ):
        fig = plt.figure(figsize=(11, 9), facecolor="#f4f6f7")
        ax = fig.add_subplot(111, projection="3d", facecolor="#f4f6f7")
        draw_scene(ax, shapes)
        fig.text(0.06, 0.94, title, fontsize=20, weight="bold", color="#153540")
        fig.text(0.06, 0.89, "SL0-P1  /  modular feet + split columns + reinforced root", fontsize=11)
        fig.text(0.06, 0.045,
                 "Exact CAD geometry. Steel fasteners required; not all are shown.\n"
                 "Prototype for fit and suspended motion; strength and physical fit unverified.", fontsize=10)
        fig.subplots_adjust(left=0, right=1, top=0.87, bottom=0.09)
        fig.savefig(printed.OUT / filename, dpi=150)
        plt.close(fig)
    print("Rendered P1 frame and local manufacturer-containing bench previews")


if __name__ == "__main__":
    main()
