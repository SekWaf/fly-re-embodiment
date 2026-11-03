"""Independent STL fixtures; no CadQuery or mesh dependency is used here."""

import importlib.util
import math
import struct
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[1] / "cad" / "stl_audit.py"
O, X, Y, Z = (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
TETRA = [(O, Y, X), (O, X, Z), (O, Z, Y), (X, Y, Z)]


def audit(path):
    assert TOOL.is_file(), "The STL audit implementation is missing"
    spec = importlib.util.spec_from_file_location("stl_audit_under_test", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.audit_stl(path)


def binary(path, triangles=TETRA, header=b"fixture", normal=(0.0, 0.0, 0.0)):
    payload = bytearray(header.ljust(80, b" ")[:80] + struct.pack("<I", len(triangles)))
    for triangle in triangles:
        values = (*normal, *(v for point in triangle for v in point))
        payload.extend(struct.pack("<12fH", *values, 0))
    path.write_bytes(payload)
    return path


def ascii_stl(path, triangles=TETRA):
    lines = ["solid tetra"]
    for triangle in triangles:
        lines.extend(["facet normal 0 0 0", "outer loop"])
        lines.extend("vertex " + " ".join(map(str, point)) for point in triangle)
        lines.extend(["endloop", "endfacet"])
    path.write_text("\n".join([*lines, "endsolid tetra", ""]))
    return path


@pytest.mark.parametrize("writer,format_name", [(binary, "binary"), (ascii_stl, "ascii")])
def test_closed_outward_tetrahedron_has_known_volume_and_dimensions(tmp_path, writer, format_name):
    result = audit(writer(tmp_path / "tetra.stl"))
    assert result["passed"]
    assert result["format"] == format_name
    assert result["triangle_count"] == 4
    assert result["bounds_mm"] == [0, 1, 0, 1, 0, 1]
    assert result["dimensions_mm"] == [1, 1, 1]
    assert result["signed_volume_mm3"] == pytest.approx(1 / 6)
    for key in (
        "boundary_edge_count",
        "nonmanifold_edge_count",
        "inconsistent_edge_count",
        "degenerate_triangle_count",
    ):
        assert result[key] == 0


def test_missing_face_is_not_watertight(tmp_path):
    result = audit(binary(tmp_path / "open.stl", TETRA[:-1]))
    assert not result["passed"]
    assert result["boundary_edge_count"] == 3


def test_one_flipped_face_has_three_inconsistent_edges(tmp_path):
    result = audit(binary(tmp_path / "flipped.stl", [TETRA[0][::-1], *TETRA[1:]]))
    assert not result["passed"]
    assert result["boundary_edge_count"] == 0
    assert result["inconsistent_edge_count"] == 3


def test_fully_inward_mesh_is_rejected_despite_consistent_edges(tmp_path):
    result = audit(binary(tmp_path / "inside_out.stl", [t[::-1] for t in TETRA]))
    assert not result["passed"]
    assert result["inconsistent_edge_count"] == 0
    assert result["signed_volume_mm3"] == pytest.approx(-1 / 6)


def test_duplicate_face_creates_nonmanifold_edges(tmp_path):
    result = audit(binary(tmp_path / "duplicate.stl", [*TETRA, TETRA[0]]))
    assert not result["passed"]
    assert result["nonmanifold_edge_count"] == 3


def test_collinear_triangle_is_degenerate(tmp_path):
    result = audit(binary(tmp_path / "flat.stl", [(O, X, (2.0, 0.0, 0.0))]))
    assert not result["passed"]
    assert result["degenerate_triangle_count"] == 1


@pytest.mark.parametrize("damage", ["short_header", "truncated", "extra_bytes", "wrong_count"])
def test_binary_length_corruption_is_rejected(tmp_path, damage):
    path = binary(tmp_path / "damaged.stl")
    payload = path.read_bytes()
    if damage == "short_header":
        payload = payload[:40]
    elif damage == "truncated":
        payload = payload[:-1]
    elif damage == "extra_bytes":
        payload += b"unexpected"
    else:
        payload = payload[:80] + struct.pack("<I", 5) + payload[84:]
    path.write_bytes(payload)
    result = audit(path)
    assert not result["passed"]
    assert result["errors"]
    assert result["bounds_mm"] is None


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_nonfinite_vertex_is_rejected(tmp_path, value):
    triangles = [(O, Y, (value, 0, 0)), *TETRA[1:]]
    result = audit(binary(tmp_path / "nonfinite.stl", triangles))
    assert not result["passed"]
    assert result["errors"]


def test_nonfinite_normal_is_rejected(tmp_path):
    assert not audit(binary(tmp_path / "normal.stl", normal=(math.nan, 0, 0)))["passed"]


def test_binary_header_starting_solid_is_not_misclassified(tmp_path):
    result = audit(binary(tmp_path / "ambiguous.stl", header=b"solid binary header"))
    assert result["passed"] and result["format"] == "binary"


def test_empty_mesh_is_rejected(tmp_path):
    assert not audit(binary(tmp_path / "empty.stl", []))["passed"]


def test_ascii_requires_complete_facets_and_rejects_trailing_garbage(tmp_path):
    path = ascii_stl(tmp_path / "ascii.stl")
    original = path.read_text()
    path.write_text(original.replace("endloop", "", 1))
    assert not audit(path)["passed"]
    path.write_text(original + "garbage\n")
    assert not audit(path)["passed"]


def test_volume_calculation_is_stable_far_from_origin(tmp_path):
    moved = [
        tuple(tuple(value + 1e9 for value in point) for point in triangle) for triangle in TETRA
    ]
    result = audit(ascii_stl(tmp_path / "translated.stl", moved))
    assert result["passed"]
    assert result["signed_volume_mm3"] == pytest.approx(1 / 6)


def test_exact_matching_does_not_close_a_small_real_crack(tmp_path):
    triangles = [((0, 0, 1e-7), Y, X), *TETRA[1:]]
    result = audit(binary(tmp_path / "crack.stl", triangles))
    assert not result["passed"] and result["boundary_edge_count"] > 0


def test_positive_total_volume_does_not_hide_an_inverted_disconnected_shell(tmp_path):
    big = [tuple(tuple(3 * value for value in point) for point in tri) for tri in TETRA]
    inverted = [tuple(tuple(value + 10 for value in point) for point in tri[::-1]) for tri in TETRA]
    result = audit(binary(tmp_path / "mixed.stl", big + inverted))
    assert result["signed_volume_mm3"] > 0
    assert not result["passed"]
    assert result["nonpositive_component_count"] == 1


def test_two_shells_touching_at_a_vertex_are_not_vertex_manifold(tmp_path):
    other = [tuple(tuple(-value for value in point) for point in tri[::-1]) for tri in TETRA]
    result = audit(binary(tmp_path / "pinched.stl", TETRA + other))
    assert result["boundary_edge_count"] == result["nonmanifold_edge_count"] == 0
    assert not result["passed"]
    assert result["nonmanifold_vertex_count"] == 1
