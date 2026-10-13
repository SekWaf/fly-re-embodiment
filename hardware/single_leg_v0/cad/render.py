"""Orthographic review sheets and previews generated from exact CAD tessellation."""

import json
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "generated"
MESHES = json.loads((OUT / "preview_meshes.json").read_text())
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "pdf.fonttype": 42})


def scene(ax, objs, elev=23, azim=-62, axes=True):
    allp = []
    for m in objs.values():
        v = np.asarray(m["vertices"])
        tri = np.asarray(m["triangles"])
        allp.append(v)
        faces = v[tri]
        normals = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
        light = np.array([0.3, -0.5, 0.8])
        light /= np.linalg.norm(light)
        # OCCT face winding can reverse between adjacent surface patches.
        # Two-sided lighting keeps coplanar triangles visually consistent.
        brightness = 0.50 + 0.48 * np.abs(normals @ light)
        colors = np.asarray(m["color"][:3])[None, :] * brightness[:, None]
        collection = Poly3DCollection(
            faces, facecolors=colors, linewidths=0, shade=False, alpha=1, rasterized=True
        )
        ax.add_collection3d(collection)
    ax.set_facecolor(ax.figure.get_facecolor())
    pts = np.concatenate(allp)
    lo = pts.min(0)
    hi = pts.max(0)
    spans = np.maximum(hi - lo, 10)
    pad = spans * 0.08 + 2
    for setter, a, b, p in zip((ax.set_xlim, ax.set_ylim, ax.set_zlim), lo, hi, pad):
        setter(a - p, b + p)
    ax.set_box_aspect(spans + 2 * pad)
    ax.view_init(elev=elev, azim=azim)
    ax.set_proj_type("ortho")
    if axes:
        ax.set_xlabel("X / mm")
        ax.set_ylabel("Y / mm")
        ax.set_zlabel("Z / mm")
        ax.tick_params(labelsize=7)
        if elev == 0 and azim == -90:
            ax.set_yticks([])
            ax.set_ylabel("")
        if elev == 90:
            ax.set_zticks([])
            ax.set_zlabel("")
    else:
        ax.set_axis_off()


fig = plt.figure(figsize=(13, 7), facecolor="#f4f6f7")
ax = fig.add_subplot(111, projection="3d")
scene(ax, MESHES["leg"], axes=False)
fig.suptitle(
    "FLY RE-EMBODIMENT  /  SINGLE LEG",
    x=0.06,
    y=0.96,
    ha="left",
    fontsize=20,
    weight="bold",
    color="#13323e",
)
fig.text(
    0.06,
    0.875,
    "SL0-R1   |   3 DOF   |   45 / 50 / 65 mm   |   XC330-T288",
    fontsize=11,
    color="#345663",
)
fig.text(
    0.06,
    0.06,
    "Teal: yaw carrier + femur    Amber: tibia    Grey: manufacturer servo CAD\nPrototype geometry - stock horn / idler - physical fit and load capacity unverified",
    fontsize=10,
    color="#345663",
)
fig.subplots_adjust(left=0.1, right=0.98, bottom=0.10, top=0.85)
fig.savefig(OUT / "single_leg_preview.png", dpi=160)
plt.close(fig)

fig = plt.figure(figsize=(11, 9), facecolor="#f4f6f7")
ax = fig.add_subplot(111, projection="3d")
scene(ax, MESHES["bench"], elev=17, azim=-65, axes=False)
fig.suptitle(
    "SINGLE-LEG TEST BENCH", x=0.06, y=0.95, ha="left", fontsize=20, weight="bold", color="#13323e"
)
fig.text(
    0.06,
    0.88,
    "300 x 240 mm base  /  250 mm columns  /  suspended leg",
    fontsize=11,
    color="#345663",
)
fig.text(
    0.06,
    0.035,
    "Force gauge + independent adjustable support are purchased instruments, omitted from this structural assembly.\nExtrusions shown as section envelopes. Fix base to bench; no powered acceptance implied.",
    fontsize=9,
    color="#345663",
)
fig.subplots_adjust(left=0.04, right=0.98, bottom=0.08, top=0.88)
fig.savefig(OUT / "test_bench_preview.png", dpi=150)
plt.close(fig)

with PdfPages(OUT / "SL0-R1_review_drawings.pdf") as pdf:
    fig = plt.figure(figsize=(16.54, 11.69))
    fig.suptitle(
        "SL0-R1 / SINGLE LEG - ASSEMBLY REVIEW",
        x=0.04,
        y=0.96,
        ha="left",
        fontsize=19,
        weight="bold",
    )
    for i, (e, a, title) in enumerate(
        [(0, -90, "SIDE / XZ"), (90, -90, "TOP / XY"), (22, -60, "ISOMETRIC")]
    ):
        ax = fig.add_subplot(2, 2, i + 1, projection="3d")
        scene(ax, MESHES["leg"], e, a)
        ax.set_title(title, fontsize=11)
    ax = fig.add_subplot(224)
    ax.axis("off")
    text = """GEOMETRY / mm, deg
Yaw-axis to hip-axis: 45.0; hip axis Z = -14.5
Femur axis spacing: 50.0
Knee axis to nominal foot centre: 65.0
Neutral joint angles: 0 / -15 / -85 degrees
Stock horn/idler faces: 29.0 apart
Each moving interface: 2.0 shim + 2.0 cheek
Horn pattern: 4 x dia 2.2 on PCD 12; centre dia 6.2
Case pattern: 16 x 30; dia 2.2 clearance

DATUM / yaw stock-horn outer face = Z0
X forward; Y left; Z up. Pitch positive raises +X.
Manufacturer STEP located from horn-face Z=6.5.
Current joint ranges are sampled, not a swept certificate.

ASSEMBLY
Use stock plastic horn + factory rear idler/cap.
24 x M2x6 TAP for moving interfaces; 24 x 2-mm shims.
16 x M2x6 TAP for hip/knee case mounting.
4 x M2x6 TAP + 0.5-mm washers in root counterbores.
Root counterbores: dia4.4 x 2 deep from underside.
Incoming heads: dia <=4.2, height <=1.5; verify physically.
Do not replace stock horn with metal N101 without datum check.

PROTOTYPE / NO PHYSICAL ACCEPTANCE
No general vendor tolerances supplied. Verify fit before power.
Wire and screw-head swept envelopes need physical checking.
3D STEP controls geometry; sheets are review drawings."""
    ax.text(0, 1, text, va="top", fontsize=9, linespacing=1.3, fontfamily="DejaVu Sans Mono")
    fig.text(
        0.04,
        0.025,
        "Fly re-embodiment | 2026-10-12 | mm | DO NOT SCALE PRINT | Sheet 1",
        fontsize=9,
    )
    fig.subplots_adjust(top=0.90, bottom=0.07, wspace=0.10, hspace=0.2)
    pdf.savefig(fig)
    plt.close(fig)
    fig = plt.figure(figsize=(16.54, 11.69))
    fig.suptitle(
        "SL0-R1 / BENCH AND LOAD ENVELOPE", x=0.04, y=0.96, ha="left", fontsize=19, weight="bold"
    )
    ax = fig.add_subplot(121, projection="3d")
    scene(ax, MESHES["bench"], 17, -65)
    ax = fig.add_subplot(122)
    ax.axis("off")
    report = json.loads((OUT / "load_analysis.json").read_text())
    maxhip = report["loaded_grid"]["max_hip_torque_Nm"]
    txt = f"""STRUCTURAL BENCH
TB01: 300 x 240 x 8, Al 6061; origin X=-160,Y=-120,Z=0
2 x 2020 extrusions: L250; centre X=-65, Y=+/-45
Root mount: Z=258..262 above base datum
Yaw stock-horn plane: Z=288
Hip axis: Z=273.5
Nominal foot centre: X=82.01, Y=0, Z=196.55
4-mm spherical tip reaches approx. Z=192.55
Adjust actual force-gauge tip after calibration; avoid lateral drag.

HOLES / TB01 / from drawing XYZ origin
2 x dia5.5: (-65,+/-45), column end mounting
4 x dia6.5: (-140,+/-100), (120,+/-100), bench clamping
6 x dia5.5: X=50,85,120; Y=+/-70, instrument fixture
Root mount: M5 holes X=-65,Y=+/-45
M5x12 upper / M5x16 lower + 1-mm washers
Nominal extrusion engagement 7 mm; supplier confirms end tapping.

RESTRICTED LOADING
Vertical force stages: 0.5 / 1.0 / 1.5 / 2.0 N
Sampled hip-relative foot region X35..55, Z-85..-70
Use only points within joint limits AND collision checks.
Hip upper-bound torque at 2 N: {maxhip:.3f} Nm
Includes 75 g moving mass at 35 mm (conservative allowance).
Manufacturer continuous estimate: 0.184 Nm; not a tested rating.
Full extension at 2 N: 0.256 Nm - prohibited in this plan.

GAUGE / NOT A DYNAMIC FORCE PLATE
Mark-10 M5-2, 10 N; AC1052 mounting interface.
Use rear load-carrying dowel; corner screws locate only.
Independent adjustable support; powered contact only after guards,
local watchdog, emergency cutoff and force-limit tests pass."""
    txt = "\n".join(textwrap.fill(line, width=72) for line in txt.splitlines())
    ax.text(0.03, 0.97, txt, va="top", fontsize=9, linespacing=1.4, fontfamily="DejaVu Sans Mono")
    fig.text(
        0.04, 0.025, "Fly re-embodiment | Prototype bench | Dimensions in mm | Sheet 2", fontsize=9
    )
    fig.subplots_adjust(top=0.90, bottom=0.07, wspace=0.08)
    pdf.savefig(fig)
    plt.close(fig)
print("Rendered PNG previews and 2-page review PDF")
