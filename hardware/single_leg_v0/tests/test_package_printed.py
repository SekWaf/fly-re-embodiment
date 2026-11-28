"""File-only packaging fixtures are not CAD or physical-validation evidence."""

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

TOOL = Path(__file__).resolve().parents[1] / "cad" / "package_printed.py"
NAMES = (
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
)


def module():
    assert TOOL.is_file(), "The print packaging implementation is missing"
    spec = importlib.util.spec_from_file_location("package_printed_under_test", TOOL)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


def bind_manifest_to_fixture_receipt(out):
    """Keep deliberate schema tests independent of the stale-manifest guard."""
    path = out / "validation.json"
    report = json.loads(path.read_text())
    report["print_manifest_sha256"] = sha((out / "print_manifest.json").read_bytes())
    write_json(path, report)


@pytest.fixture
def inputs(tmp_path):
    root = tmp_path / "single_leg_v0"
    out = root / "generated" / "printed"
    out.mkdir(parents=True)
    (root / "cad").mkdir()
    source = b"source fixture, no CAD import\n"
    (root / "cad/pipeline.py").write_bytes(source)
    expected = {"cad/pipeline.py": sha(source)}
    parts = {}
    for index, name in enumerate(NAMES):
        step, stl = f"authored STEP fixture {name}".encode(), f"STL fixture {name}".encode()
        (out / f"{name}.step").write_bytes(step)
        (out / f"{name}.stl").write_bytes(stl)
        parts[name] = {
            "quantity": 2 if index == 1 else 1,
            "step_sha256": sha(step),
            "stl_sha256": sha(stl),
        }
    frame = b"project-authored frame fixture"
    (out / "printed_frame.step").write_bytes(frame)
    manifest = {
        "revision": "SL0-P1",
        "parts": parts,
        "source_sha256": expected,
        "frame_step_sha256": sha(frame),
    }
    report = {
        "status": "complete",
        "passed": True,
        "source_sha256": expected,
        "source_sha256_after": expected,
        "parts": [{"part": name, "passed": True} for name in NAMES],
    }
    write_json(out / "print_manifest.json", manifest)
    report["print_manifest_sha256"] = sha((out / "print_manifest.json").read_bytes())
    write_json(out / "validation.json", report)
    (root / "PRINTED_PROTOTYPE.md").write_text(
        "# 打印原型\n先打印试配件，再检查装配间隙。\n", encoding="utf-8"
    )
    (root / "LICENSE").write_bytes(b"License fixture\n")
    (out / "printed_frame_preview.png").write_bytes(b"PNG fixture")
    for name in (
        "single_leg_assembly.step",
        "test_bench_assembly.step",
        "bench_preview.png",
        "old_single_leg_assembly.step",
        "unrelated.stl",
    ):
        (out / name).write_bytes(b"MUST NEVER BE PACKAGED")
    return root, out, expected


def test_complete_inputs_create_a_verified_scoped_print_package(inputs):
    root, out, expected = inputs
    api = module()
    api.validate_inputs(root, out, expected)
    target = api.package(root, out, expected)
    assert target == out / "SL0-P1_PETG_print_package.zip"
    prefix = "SL0-P1_PETG/"
    with ZipFile(target) as archive:
        assert archive.testzip() is None
        names = archive.namelist()
        assert len(names) == len(set(names))
        assert all(name.startswith(prefix) for name in names)
        assert len([name for name in names if name.startswith(prefix + "STL/")]) == 10
        assert len([name for name in names if name.startswith(prefix + "STEP/")]) == 10
        assert prefix + "STL/TB01P_foot__qty-2.stl" in names
        assert prefix + "ASSEMBLY/printed_frame.step" in names
        assert not any(name.endswith(".zip") for name in names)
        assert not any(
            "single_leg_assembly" in name
            or "test_bench_assembly" in name
            or "bench_preview" in name
            or "unrelated" in name
            for name in names
        )
        # The package embeds the file's raw bytes; read_text would turn
        # Windows CRLF into LF and make this comparison fail on Windows.
        document = (root / "PRINTED_PROTOTYPE.md").read_bytes().decode("utf-8")
        assert document in archive.read(prefix + "01_START_HERE.txt").decode("utf-8")
        readme = archive.read(prefix + "README.txt").decode("utf-8")
        assert "https://github.com/SekWaf/fly-re-embodiment" in readme
        assert "hardware/single_leg_v0/cad/" in readme
        assert "GPL" in readme
        receipt = json.loads(archive.read(prefix + "package_manifest.json"))
        assert set(receipt["files_sha256"]) == {
            name[len(prefix) :] for name in names if name != prefix + "package_manifest.json"
        }
        for name, digest in receipt["files_sha256"].items():
            assert sha(archive.read(prefix + name)) == digest
    checksum = Path(str(target) + ".sha256").read_text()
    assert checksum == f"{sha(target.read_bytes())}  {target.name}\n"


@pytest.mark.parametrize(
    "state", ["failed", "incomplete", "missing", "stale", "changed_during_validation"]
)
def test_rejects_failed_missing_or_stale_validation(inputs, state):
    root, out, expected = inputs
    report_path = out / "validation.json"
    report = json.loads(report_path.read_text())
    if state == "missing":
        report_path.unlink()
    else:
        if state == "failed":
            report["passed"] = False
        elif state == "incomplete":
            report["status"] = "incomplete"
        elif state == "stale":
            report["source_sha256"] = {"cad/pipeline.py": "0" * 64}
        else:
            report["source_sha256_after"] = {"cad/pipeline.py": "0" * 64}
        write_json(report_path, report)
    with pytest.raises(ValueError):
        module().validate_inputs(root, out, expected)


@pytest.mark.parametrize(
    "name", ["SL02P_yaw_carrier.stl", "SL02P_yaw_carrier.step", "printed_frame.step"]
)
def test_rejects_changed_geometry_bytes(inputs, name):
    root, out, expected = inputs
    (out / name).write_bytes(b"changed after validation")
    with pytest.raises(ValueError):
        module().validate_inputs(root, out, expected)


def test_rejects_stl_and_manifest_changed_together_after_validation(inputs):
    root, out, expected = inputs
    changed = b"unvalidated replacement geometry"
    (out / "SL02P_yaw_carrier.stl").write_bytes(changed)
    path = out / "print_manifest.json"
    manifest = json.loads(path.read_text())
    manifest["parts"]["SL02P_yaw_carrier"]["stl_sha256"] = sha(changed)
    write_json(path, manifest)
    with pytest.raises(ValueError):
        module().validate_inputs(root, out, expected)


def test_rejects_missing_frame_fingerprint(inputs):
    root, out, expected = inputs
    path = out / "print_manifest.json"
    manifest = json.loads(path.read_text())
    del manifest["frame_step_sha256"]
    write_json(path, manifest)
    bind_manifest_to_fixture_receipt(out)
    with pytest.raises(ValueError):
        module().validate_inputs(root, out, expected)


def test_rejects_manifest_with_stale_sources(inputs):
    root, out, expected = inputs
    path = out / "print_manifest.json"
    manifest = json.loads(path.read_text())
    manifest["source_sha256"] = {"cad/pipeline.py": "0" * 64}
    write_json(path, manifest)
    bind_manifest_to_fixture_receipt(out)
    with pytest.raises(ValueError):
        module().validate_inputs(root, out, expected)


def test_rejects_current_source_change_even_if_caller_passes_old_hashes(inputs):
    root, out, expected = inputs
    (root / "cad/pipeline.py").write_bytes(b"changed source")
    with pytest.raises(ValueError):
        module().validate_inputs(root, out, expected)


@pytest.mark.parametrize("change", ["missing", "extra", "duplicate", "failed"])
def test_rejects_invalid_validated_part_set(inputs, change):
    root, out, expected = inputs
    path = out / "validation.json"
    report = json.loads(path.read_text())
    if change == "missing":
        report["parts"].pop()
    elif change == "extra":
        report["parts"].append({"part": "other", "passed": True})
    elif change == "duplicate":
        report["parts"].append(report["parts"][0])
    else:
        report["parts"][0]["passed"] = False
    write_json(path, report)
    with pytest.raises(ValueError):
        module().validate_inputs(root, out, expected)


@pytest.mark.parametrize("quantity", [0, -1, 1.5, True, "2"])
def test_rejects_nonpositive_or_noninteger_quantities(inputs, quantity):
    root, out, expected = inputs
    path = out / "print_manifest.json"
    manifest = json.loads(path.read_text())
    manifest["parts"][NAMES[0]]["quantity"] = quantity
    write_json(path, manifest)
    bind_manifest_to_fixture_receipt(out)
    with pytest.raises(ValueError):
        module().validate_inputs(root, out, expected)


def test_rejects_unapproved_part_names_even_when_receipt_agrees(inputs):
    root, out, expected = inputs
    path = out / "print_manifest.json"
    manifest = json.loads(path.read_text())
    manifest["parts"]["single_leg_assembly"] = manifest["parts"].pop(NAMES[0])
    write_json(path, manifest)
    path = out / "validation.json"
    report = json.loads(path.read_text())
    report["parts"][0]["part"] = "single_leg_assembly"
    write_json(path, report)
    bind_manifest_to_fixture_receipt(out)
    with pytest.raises(ValueError):
        module().validate_inputs(root, out, expected)


def test_validation_failure_preserves_existing_package(inputs):
    root, out, expected = inputs
    target = out / "SL0-P1_PETG_print_package.zip"
    target.write_bytes(b"old complete package")
    (out / "validation.json").unlink()
    with pytest.raises(ValueError):
        module().package(root, out, expected)
    assert target.read_bytes() == b"old complete package"


def test_import_does_not_import_cadquery(inputs):
    module()  # Makes the missing implementation fail as an assertion during RED.
    code = (
        "import sys; "
        f"sys.path.insert(0, {str(TOOL.parent)!r}); "
        "import package_printed; assert 'cadquery' not in sys.modules"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
