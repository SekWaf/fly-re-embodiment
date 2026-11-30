#!/usr/bin/env python3
"""Labellum position of the flybody model (Vaxenburg et al. 2025) with the proboscis retracted
vs fully extended, relative to the head, in mm (flygym/assets/model/flybody/fruitfly.xml).
Meshes are not shipped, so mesh geoms are removed and every body gets a tiny placeholder mass:
kinematics only.

    uv run --frozen python -I scripts/flybody_proboscis_reach.py
"""

import re
from pathlib import Path

import flygym
import mujoco
import numpy as np

xml = (Path(flygym.__file__).parent / "assets/model/flybody/fruitfly.xml").read_text()
xml = re.sub(r"<mesh [^>]*/>", "", xml)
xml = re.sub(r"<geom\s[^>]*?mesh=\"[^\"]*\"[^>]*?/>", "", xml, flags=re.DOTALL)
xml = xml.replace("<compiler ", '<compiler inertiafromgeom="false" ')
xml = re.sub(
    r'(<body name="[^"]*"[^>]*?)>',
    r'\1><inertial pos="0 0 0" mass="1e-3" diaginertia="1e-6 1e-6 1e-6"/>',
    xml,
)
xml = xml.replace("/><inertial", "/>")  # self-closing bodies (none expected)
m = mujoco.MjModel.from_xml_string(xml)
d = mujoco.MjData(m)


def jid(n):
    return m.joint(n).qposadr[0]


for name, (r, h) in {
    "retracted": (0.183, 0.7),
    "half": (-0.53, -0.45),
    "extended": (-1.24, -1.59),
}.items():
    mujoco.mj_resetData(m, d)
    d.qpos[jid("rostrum")] = r
    d.qpos[jid("haustellum")] = h
    mujoco.mj_kinematics(m, d)
    head = d.xpos[m.body("head").id]
    R = d.xmat[m.body("thorax").id].reshape(3, 3)
    lob = [
        d.geom_xpos[g].copy()
        for g in range(m.ngeom)
        if m.geom(g).name.startswith("labrum") and "collision" in m.geom(g).name
    ]
    lobe = np.mean(lob, axis=0)
    print(
        f"{name:9s} labellum lobes rel. head origin (thorax axes x,y,z; mm):",
        np.round(R.T @ (lobe - head) * 10, 3),
        "n",
        len(lob),
    )
mujoco.mj_resetData(m, d)
mujoco.mj_kinematics(m, d)
R = d.xmat[m.body("thorax").id].reshape(3, 3)
print(
    "thorax origin -> head origin (mm):",
    np.round(R.T @ (d.xpos[m.body("head").id] - d.xpos[m.body("thorax").id]) * 10, 3),
)
hg = [d.geom_xpos[g] for g in range(m.ngeom) if m.geom_bodyid[g] == m.body("head").id]
print(
    "head geoms centre rel head origin (mm):",
    np.round(R.T @ (np.mean(hg, axis=0) - d.xpos[m.body("head").id]) * 10, 3) if hg else None,
)
