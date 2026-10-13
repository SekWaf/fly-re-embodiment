"""Package local design outputs with hashes; do not upload or change licensing."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def main():
    report = json.loads((ROOT / "generated/cad_validation.json").read_text())
    if report["status"] != "complete" or not report["passed"]:
        raise ValueError("Complete passing CAD checks are required before packaging")
    fingerprints = report.get("source_sha256", {})
    if not fingerprints:
        raise ValueError("CAD receipt must fingerprint its source inputs")
    for name, expected in fingerprints.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"CAD source changed since validation: {name}")
    files = set(ROOT.glob("*.md"))
    files.update(ROOT / n for n in ("design.json", "pyproject.toml", "uv.lock", "LICENSE"))
    files.update((ROOT / "cad").glob("*.py"))
    files.update((ROOT / "tests").glob("*.py"))
    files.update(
        ROOT / "vendor" / n
        for n in (
            "download_manifest.json",
            "verified_dimensions.json",
            "horn_alignment_audit.json",
            "horn_cad_kernel_validation.json",
        )
    )
    files.add(ROOT / "vendor/SOURCES.md")
    files.update(
        p
        for p in (ROOT / "generated").iterdir()
        if p.is_file() and p.name not in ("preview_meshes.json", "package_manifest.json")
    )
    hashes = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)
    }
    manifest = ROOT / "generated/package_manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "revision": "SL0-R1",
                "physical_validation": False,
                "rights": "Manufacturer geometry in assemblies/previews retains its original rights. Local reference package; no redistribution license implied.",
                "vendor_binaries": "Not included separately. Retrieve through cad/fetch_vendor.py.",
                "files_sha256": hashes,
            },
            indent=2,
        )
        + "\n"
    )
    files.add(manifest)
    target = ROOT / "SL0-R1_design_package.zip"
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        for p in sorted(files):
            archive.write(p, Path("SL0-R1") / p.relative_to(ROOT))
    with ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise ValueError("ZIP verification failed")
    print(json.dumps({"path": str(target), "files": len(files), "bytes": target.stat().st_size}))


if __name__ == "__main__":
    main()
