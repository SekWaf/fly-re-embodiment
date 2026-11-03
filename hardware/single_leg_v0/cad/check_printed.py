"""Audit SL0-P1 exported solids, print meshes and sampled assembled clearance.

This is geometric evidence, not a strength, fatigue, thermal or physical-fit
certificate. The original manufacturer's geometry remains outside Git.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import time
from datetime import UTC, datetime

import build
import build_printed as printed
import cadquery as cq
import check_cad as reference
from stl_audit import audit_stl


def check_exports(parts, manifest):
    rows = []
    for name, shape in parts.items():
        entry = manifest["parts"][name]
        step_path, stl_path = printed.OUT / f"{name}.step", printed.OUT / f"{name}.stl"
        disk = cq.importers.importStep(str(step_path)).val()
        mesh = audit_stl(stl_path)
        expected = printed.print_pose(shape, entry["print_rotation_deg"]).BoundingBox()
        dims = [expected.xlen, expected.ylen, expected.zlen]
        hash_ok = (
            hashlib.sha256(step_path.read_bytes()).hexdigest() == entry["step_sha256"]
            and hashlib.sha256(stl_path.read_bytes()).hexdigest() == entry["stl_sha256"]
        )
        volume_error = abs(mesh["signed_volume_mm3"] - shape.Volume())
        row = {
            "part": name, "export_hashes_match": hash_ok,
            "source_valid": shape.isValid(), "step_valid": disk.isValid(),
            "source_solid_count": len(shape.Solids()), "step_solid_count": len(disk.Solids()),
            "source_volume_mm3": shape.Volume(), "step_volume_mm3": disk.Volume(),
            "mesh_volume_error_mm3": volume_error,
            "expected_print_dimensions_mm": dims, "stl": mesh,
        }
        row["passed"] = (
            hash_ok and row["source_valid"] and row["step_valid"]
            and row["source_solid_count"] == row["step_solid_count"] == 1
            and abs(shape.Volume() - disk.Volume()) < 0.01
            and abs(shape.Volume() - entry["volume_mm3"]) < 0.01
            and mesh["passed"] and volume_error < max(0.1, shape.Volume() * 0.01)
            and all(abs(a - b) < 0.08 for a, b in zip(mesh["dimensions_mm"], dims))
            # XY curve extrema can lie between mesh vertices; allow the export
            # chord tolerance. The planar printing face must still be on Z=0.
            and all(-1e-4 <= mesh["bounds_mm"][i] <= 0.04 for i in (0, 2))
            and abs(mesh["bounds_mm"][4]) < 1e-4
            and all(d < maximum - 1 for d, maximum in zip(dims, printed.BUILD_VOLUME_MM))
        )
        rows.append(row)
    return rows


def pose_checks(shapes, threshold=0.1):
    """Same exact-common criterion as R1; calculate expensive bounds once."""
    bounds = {name: shape.BoundingBox() for name, shape in shapes.items()}
    exclusions = {
        frozenset(("tibia_yoke", "M3_tip_stud_envelope")): "expected M3 foot stud/drill thread envelope",
        frozenset(("foot_tip", "M3_tip_stud_envelope")): "expected M3 threaded engagement after tapping the rigid PETG cap pilot bore",
    }
    rows = []
    for (na, a), (nb, b) in itertools.combinations(shapes.items(), 2):
        ba, bb = bounds[na], bounds[nb]
        disjoint = any(getattr(ba, axis + "max") <= getattr(bb, axis + "min")
                       or getattr(bb, axis + "max") <= getattr(ba, axis + "min") for axis in "xyz")
        volume = 0.0 if disjoint else max(0.0, a.intersect(b).Volume())
        exclusion = exclusions.get(frozenset((na, nb)))
        rows.append({"parts": [na, nb], "volume_mm3": volume,
                     "method": "disjoint_or_touching_bounds" if disjoint else "occt_brep_common",
                     "exclusion": exclusion,
                     "unexpected_penetration": volume > threshold and exclusion is None})
    return rows


def main():
    start = time.perf_counter()
    report_path = printed.OUT / "validation.json"
    report = {
        "revision": printed.REVISION, "status": "incomplete", "passed": False,
        "started_utc": datetime.now(UTC).isoformat(), "physical_validation": False,
        "structural_load_capacity_verified": False, "cadquery_version": cq.__version__,
        "source_sha256": printed.source_hashes(), "threshold_mm3": 0.1,
        "limitations": [
            "Discrete poses only; no continuous swept-volume or complete assembly-path proof.",
            "Printing orientation, fit, creep, strength and layer adhesion require physical tests.",
            "A zero-overlap result does not establish positive clearance under manufacturing errors.",
            "R1's candidate 2-N loading regime is not accepted for this printed fixture.",
            "Manufacturer's screw heads, wires and connectors are not fully represented.",
            "PETG/FDM geometry requires support removal, hole finishing and physical qualification.",
        ],
        "poses": [],
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    manifest_bytes = (printed.OUT / "print_manifest.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    report["print_manifest_sha256"] = hashlib.sha256(manifest_bytes).hexdigest()
    report["manifest_sources_match"] = manifest["source_sha256"] == report["source_sha256"]
    parts = printed.make_parts()
    report["parts"] = check_exports(parts, manifest)
    servo = build.vendor_servo()
    vendor_record = next(row for row in json.loads((build.ROOT / "vendor/download_manifest.json").read_text())
                         if row["file"] == "x330_cad.step")
    vendor_sha = hashlib.sha256((build.ROOT / "vendor/x330_cad.step").read_bytes()).hexdigest()
    report["vendor_sha256"] = vendor_sha
    report["vendor_hash_matches"] = vendor_sha == vendor_record["sha256"]
    legacy = printed.legacy_parts(parts)
    report["servo_datum"] = reference.datum_check(servo)
    report["body_mount_holes"] = reference.hole_checks(legacy, build.CFG)
    report["root_counterbores"] = reference.counterbore_checks(legacy, servo, build.CFG)
    report["insertion_slots"] = reference.insertion_slot_checks(legacy, build.CFG)
    poses = [("neutral", build.CFG["neutral_deg"])]
    poses.extend((f"limit_corner_{i}", list(q)) for i, q in enumerate(
        itertools.product(*build.CFG["unloaded_limits_deg"]), start=1))
    for name, limit in zip(("yaw_mid_min", "yaw_mid_max"), build.CFG["unloaded_limits_deg"][0]):
        q = list(build.CFG["neutral_deg"])
        q[0] = (q[0] + limit) / 2
        poses.append((name, q))
    for name, q in poses:
        shapes = printed.bench_shapes(parts, servo, q)
        pairs = pose_checks(shapes, report["threshold_mm3"])
        collisions = [p for p in pairs if p["unexpected_penetration"]]
        report["poses"].append({
            "name": name, "angles_deg": q, "objects": len(shapes),
            "pairs_checked": len(pairs), "unexpected_penetrations": collisions,
            "pairs_with_nonzero_volume": [p for p in pairs if p["volume_mm3"] > 1e-6],
        })
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"pose": name, "pairs": len(pairs), "collisions": collisions}), flush=True)
    report["source_sha256_after"] = printed.source_hashes()
    report["sources_unchanged_during_run"] = report["source_sha256_after"] == report["source_sha256"]
    report["unexpected_penetration_count"] = sum(len(p["unexpected_penetrations"]) for p in report["poses"])
    report["passed"] = (
        report["manifest_sources_match"] and report["sources_unchanged_during_run"]
        and report["vendor_hash_matches"] and report["servo_datum"]["passed"]
        and all(p["passed"] for p in report["parts"] + report["body_mount_holes"] + report["insertion_slots"])
        and report["root_counterbores"]["passed"] and report["unexpected_penetration_count"] == 0
    )
    report["status"] = "complete"
    report["elapsed_s"] = time.perf_counter() - start
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("passed", "elapsed_s", "unexpected_penetration_count")}), flush=True)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
