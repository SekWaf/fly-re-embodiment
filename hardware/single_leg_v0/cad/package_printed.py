"""Package only SL0-P1 project-authored print deliverables after file validation.

The file-only validate_inputs/package APIs do not import CadQuery. Geometry is
accepted only through the existing complete passing receipt and matching file
and source hashes; packaging is not an additional physical-fit certification.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ARCHIVE_ROOT = "SL0-P1_PETG"
PACKAGE_NAME = "SL0-P1_PETG_print_package.zip"
PART_NAMES = frozenset(
    {
        "SL01P_root_mount",
        "TB01P_foot",
        "TB02P_column_segment",
        "TB03P_rear_beam",
        "TB04P_alignment_pin",
        "SL02P_yaw_carrier",
        "SL03P_femur_yoke",
        "SL04P_tibia_yoke",
        "SL05P_tip_cap",
        "CP01_case_fit_coupon",
    }
)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise ValueError(f"Required package input is missing or unreadable: {path}") from exc


def _json(data: bytes, label: str) -> dict:
    try:
        value = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid UTF-8 JSON: {label}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {label}")  # noqa: TRY004 - invalid file schema
    return value


def _check_sources(root: Path, expected: dict[str, str]) -> None:
    if not isinstance(expected, dict) or not expected:
        raise ValueError("Current source fingerprints must be a nonempty mapping")
    for name, digest in expected.items():
        if (
            not isinstance(name, str)
            or not isinstance(digest, str)
            or not re.fullmatch(r"[0-9a-f]{64}", digest)
        ):
            raise ValueError("Invalid source fingerprint entry")
        relative = PurePosixPath(name)
        if relative.is_absolute() or ".." in relative.parts or "\\" in name:
            raise ValueError(f"Source path must be project-relative: {name}")
        if _sha(_read(root / name)) != digest:
            raise ValueError(f"Current source no longer matches the expected fingerprint: {name}")


def validate_inputs(root: Path, out: Path, expected_source_hashes: dict[str, str]) -> dict:
    """Return validated metadata and immutable byte snapshots for approved files.

    Raises ValueError on missing, stale, failed, or inconsistent inputs. The
    caller supplies current source hashes (the CLI uses build_printed's function)
    and those hashes are also independently compared with source bytes on disk.
    No directory glob is used, so vendor-bearing local assemblies cannot enter.
    """
    root, out = Path(root), Path(out)
    _check_sources(root, expected_source_hashes)
    manifest_bytes = _read(out / "print_manifest.json")
    validation_bytes = _read(out / "validation.json")
    manifest = _json(manifest_bytes, "print_manifest.json")
    validation = _json(validation_bytes, "validation.json")
    if validation.get("status") != "complete" or validation.get("passed") is not True:
        raise ValueError("Complete passing geometry validation is required before packaging")
    if validation.get("print_manifest_sha256") != _sha(manifest_bytes):
        raise ValueError("Print manifest bytes do not match the validation receipt fingerprint")
    if manifest.get("revision") != "SL0-P1":
        raise ValueError("Only the SL0-P1 print manifest is supported")
    for label, fingerprints in (
        ("validation source_sha256", validation.get("source_sha256")),
        ("validation source_sha256_after", validation.get("source_sha256_after")),
        ("print manifest source_sha256", manifest.get("source_sha256")),
    ):
        if fingerprints != expected_source_hashes:
            raise ValueError(f"Stale or missing source fingerprints: {label}")
    parts = manifest.get("parts")
    if not isinstance(parts, dict) or set(parts) != PART_NAMES:
        raise ValueError(
            "Print manifest must contain exactly the ten approved project-authored parts"
        )
    checks = validation.get("parts")
    if not isinstance(checks, list) or not all(isinstance(row, dict) for row in checks):
        raise ValueError("Validation must contain a check_exports part list")
    names = [row.get("part") for row in checks]
    if (
        any(not isinstance(name, str) for name in names)
        or len(names) != len(parts)
        or len(set(names)) != len(names)
        or set(names) != set(parts)
    ):
        raise ValueError("Validated part set does not exactly match the print manifest")
    if not all(row.get("passed") is True for row in checks):
        raise ValueError("Every exported part must have passed validation")

    files = {"print_manifest.json": manifest_bytes, "validation.json": validation_bytes}
    for name, entry in sorted(parts.items()):
        if not isinstance(entry, dict):
            raise ValueError(f"Invalid manifest part record: {name}")  # noqa: TRY004 - invalid file schema
        quantity = entry.get("quantity")
        if type(quantity) is not int or quantity < 1:
            raise ValueError(f"Print quantity must be a positive integer: {name}")
        for extension, directory in (("stl", "STL"), ("step", "STEP")):
            data = _read(out / f"{name}.{extension}")
            if _sha(data) != entry.get(f"{extension}_sha256"):
                raise ValueError(f"Export changed or lacks a fingerprint: {name}.{extension}")
            packaged_name = f"{name}__qty-{quantity}.stl" if extension == "stl" else f"{name}.step"
            files[f"{directory}/{packaged_name}"] = data
    frame = _read(out / "printed_frame.step")
    if _sha(frame) != manifest.get("frame_step_sha256"):
        raise ValueError("printed_frame.step changed or is missing frame_step_sha256")
    files["ASSEMBLY/printed_frame.step"] = frame
    files["printed_frame_preview.png"] = _read(out / "printed_frame_preview.png")
    files["LICENSE"] = _read(root / "LICENSE")
    document = _read(root / "PRINTED_PROTOTYPE.md")
    try:
        document.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("PRINTED_PROTOTYPE.md must contain complete UTF-8 text") from exc
    files["01_START_HERE.txt"] = (
        "SL0-P1 PETG 打印交付包\n请先打印 CP01_case_fit_coupon 进行实物试配，再安排整套打印。\n"
        "以下为 PRINTED_PROTOTYPE.md 完整原文；本包尚未完成实物配合或承载验证。\n\n"
    ).encode() + document
    lines = [
        "SL0-P1 PETG 打印文件",
        "",
        "先阅读 01_START_HERE.txt。尺寸单位为 mm，切片时不要自动缩放。",
        "STL/：已经摆放的打印网格；__qty-N 表示该文件需打印 N 件。",
        "STEP/：十种自制零件的工程坐标模型。",
        "ASSEMBLY/printed_frame.step：自制台架和项目绘制的紧固件包络。",
        "printed_frame_preview.png：自制台架预览。",
        "print_manifest.json：材料、数量、打印方向和加工说明。",
        "validation.json：几何检查收据；不等于实物验收。",
        "package_manifest.json：包内其他所有文件的 SHA256。",
        "",
        "打印数量：",
    ]
    lines.extend(f"{name}: {entry['quantity']} 件" for name, entry in sorted(parts.items()))
    lines.extend(
        [
            f"合计 {sum(entry['quantity'] for entry in parts.values())} 件 / 10 种。",
            "",
            "包含 LICENSE。原厂舵机几何、含原厂几何的装配和 bench_preview.png 均不在本包内。",
            "项目代码许可：GPL-3.0-or-later，完整条款见 LICENSE。",
            "公开源码仓库：https://github.com/SekWaf/fly-re-embodiment",
            "对应 CAD 源码：hardware/single_leg_v0/cad/；配置和依赖位于 hardware/single_leg_v0/ 的 design.json、pyproject.toml、uv.lock。",
            "源码页面：https://github.com/SekWaf/fly-re-embodiment/tree/main/hardware/single_leg_v0/cad",
            "请按 package_manifest.json 的 source_sha256 核对对应源码版本。",
            "01_START_HERE.txt 内的相对 .md 链接指仓库 hardware/single_leg_v0/ 目录下的对应页面。",
            "",
        ]
    )
    files["README.txt"] = "\n".join(lines).encode("utf-8")
    return {"manifest": manifest, "validation": validation, "files": files}


def package(root: Path, out: Path, expected_source_hashes: dict[str, str]) -> Path:
    """Create a CRC-checked ZIP atomically, preserving old output on rejection."""
    root, out = Path(root), Path(out)
    inputs = validate_inputs(root, out, expected_source_hashes)
    files = inputs["files"]
    receipt = {
        "revision": "SL0-P1",
        "archive_root": ARCHIVE_ROOT,
        "physical_validation": False,
        "geometry_scope": "Ten approved project-authored parts and printed_frame; manufacturer-bearing assemblies/previews excluded.",
        "source_sha256": dict(expected_source_hashes),
        "printed_piece_count": sum(
            part["quantity"] for part in inputs["manifest"]["parts"].values()
        ),
        "files_sha256": {name: _sha(data) for name, data in sorted(files.items())},
        "manifest_hash_scope": "All other ZIP entries; this manifest cannot hash itself. The external .sha256 binds the entire ZIP.",
    }
    files["package_manifest.json"] = (
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    target = out / PACKAGE_NAME
    with TemporaryDirectory(prefix=".package-printed-", dir=out) as temporary:
        temp_zip = Path(temporary) / PACKAGE_NAME
        with ZipFile(temp_zip, "w", compression=ZIP_DEFLATED) as archive:
            for name, data in sorted(files.items()):
                info = ZipInfo(f"{ARCHIVE_ROOT}/{name}", date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                archive.writestr(info, data)
        with ZipFile(temp_zip) as archive:
            if archive.testzip() is not None:
                raise ValueError("Temporary ZIP failed CRC verification")
            if set(archive.namelist()) != {f"{ARCHIVE_ROOT}/{name}" for name in files}:
                raise ValueError("Temporary ZIP contains unexpected entries")
        _check_sources(root, expected_source_hashes)
        checksum = f"{_sha(temp_zip.read_bytes())}  {target.name}\n"
        temp_sum = Path(temporary) / (PACKAGE_NAME + ".sha256")
        temp_sum.write_text(checksum, encoding="ascii")
        temp_zip.replace(target)
        temp_sum.replace(Path(str(target) + ".sha256"))
    return target


def main():
    # The CLI needs the canonical source list; tests and file validation do not
    # pay the CadQuery import cost or execute any CAD generation.
    import build_printed

    root = Path(__file__).resolve().parents[1]
    target = package(root, build_printed.OUT, build_printed.source_hashes())
    print(
        json.dumps(
            {
                "path": str(target),
                "bytes": target.stat().st_size,
                "sha256": _sha(target.read_bytes()),
                "checksum_path": str(target) + ".sha256",
            }
        )
    )


if __name__ == "__main__":
    main()
