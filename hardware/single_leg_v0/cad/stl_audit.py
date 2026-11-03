"""Dependency-free structural audit of a binary or single-solid ASCII STL.

Coordinates are interpreted as millimetres; STL itself stores no units. Vertices
match by exact decoded numeric equality (binary float32 values are promoted to
Python float); no rounding, tolerance welding, or mesh repair is performed.
Stored normals need only be finite: orientation is determined from triangle
winding. Every disconnected surface component must have positive signed volume.
This deliberately conservative policy rejects negative inner cavity shells too;
shell nesting/solid occupancy and self-intersection are not classified.

Passing proves these stated mesh checks, not printability, adequate wall
thickness, intended dimensions, material strength, clearance, or physical fit.
Malformed input returns passed=False with errors and unset geometry metrics.
"""

import math
import struct
from collections import defaultdict
from pathlib import Path


def _parse_binary(data):
    if len(data) < 84:
        raise ValueError("Binary STL is shorter than its 84-byte header/count")
    count = struct.unpack_from("<I", data, 80)[0]
    if len(data) != 84 + 50 * count:
        raise ValueError("Binary STL byte length does not match its triangle count")
    triangles = []
    for offset in range(84, len(data), 50):
        numbers = struct.unpack_from("<12f", data, offset)
        if not all(math.isfinite(value) for value in numbers):
            raise ValueError("Binary STL contains a nonfinite vertex or normal")
        triangles.append((numbers[3:6], numbers[6:9], numbers[9:12]))
    return triangles


def _parse_ascii(data):
    try:
        lines = [line.strip() for line in data.decode("ascii").splitlines() if line.strip()]
    except UnicodeDecodeError as exc:
        raise ValueError("ASCII STL contains non-ASCII bytes") from exc
    if not lines or lines[0].split(maxsplit=1)[0] != "solid":
        raise ValueError("ASCII STL must start with solid")
    triangles, index = [], 1
    while index < len(lines) and lines[index].split(maxsplit=1)[0] != "endsolid":
        facet = lines[index : index + 7]
        if len(facet) != 7:
            raise ValueError("ASCII STL facet is truncated")
        normal = facet[0].split()
        if len(normal) != 5 or normal[:2] != ["facet", "normal"]:
            raise ValueError("ASCII STL requires facet normal followed by three numbers")
        if facet[1].split() != ["outer", "loop"] or facet[5:] != ["endloop", "endfacet"]:
            raise ValueError("ASCII STL facet has an invalid loop/end structure")
        numbers = [float(value) for value in normal[2:]]
        triangle = []
        for line in facet[2:5]:
            tokens = line.split()
            if len(tokens) != 4 or tokens[0] != "vertex":
                raise ValueError("ASCII STL requires exactly three vertices per facet")
            point = tuple(float(value) for value in tokens[1:])
            numbers.extend(point)
            triangle.append(point)
        if not all(math.isfinite(value) for value in numbers):
            raise ValueError("ASCII STL contains a nonfinite vertex or normal")
        triangles.append(tuple(triangle))
        index += 7
    if index != len(lines) - 1 or lines[index].split(maxsplit=1)[0] != "endsolid":
        raise ValueError("ASCII STL needs a final endsolid without trailing content")
    return triangles


def _subtract(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _geometry(triangles):
    vertices, vertex_ids, faces = [], {}, []
    edges = defaultdict(list)
    links = defaultdict(lambda: defaultdict(set))
    degenerate = 0
    for face_index, triangle in enumerate(triangles):
        indices = []
        for point in triangle:
            if point not in vertex_ids:
                vertex_ids[point] = len(vertices)
                vertices.append(point)
            indices.append(vertex_ids[point])
        faces.append(tuple(indices))
        area_vector = _cross(
            _subtract(triangle[1], triangle[0]), _subtract(triangle[2], triangle[0])
        )
        if not all(math.isfinite(value) for value in area_vector):
            raise ValueError("Coordinates exceed the finite range of geometric arithmetic")
        if area_vector == (0, 0, 0):
            degenerate += 1
        for a, b in zip(indices, indices[1:] + indices[:1]):
            key = (min(a, b), max(a, b))
            edges[key].append((face_index, 1 if a < b else -1))
        for center, a, b in (
            (indices[0], indices[1], indices[2]),
            (indices[1], indices[2], indices[0]),
            (indices[2], indices[0], indices[1]),
        ):
            links[center][a].add(b)
            links[center][b].add(a)

    parent = list(range(len(faces)))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    boundary = nonmanifold = inconsistent = 0
    for incidents in edges.values():
        boundary += len(incidents) == 1
        nonmanifold += len(incidents) > 2
        inconsistent += len(incidents) == 2 and incidents[0][1] == incidents[1][1]
        root = find(incidents[0][0])
        for face_index, _ in incidents[1:]:
            parent[find(face_index)] = root

    bad_vertices = 0
    for neighbors in links.values():
        visited, pending = set(), [next(iter(neighbors))]
        while pending:
            vertex = pending.pop()
            if vertex not in visited:
                visited.add(vertex)
                pending.extend(neighbors[vertex] - visited)
        if len(visited) != len(neighbors) or any(
            len(adjacent) != 2 for adjacent in neighbors.values()
        ):
            bad_vertices += 1

    components = defaultdict(list)
    for index in range(len(faces)):
        components[find(index)].append(index)
    volumes = []
    for component in components.values():
        # Each closed component gets a nearby reference, avoiding cancellation
        # from translating a small object a large distance from the world origin.
        reference = triangles[component[0]][0]
        terms = []
        for index in component:
            a, b, c = (_subtract(point, reference) for point in triangles[index])
            terms.append(sum(x * y for x, y in zip(a, _cross(b, c))) / 6)
        volume = math.fsum(terms)
        if not math.isfinite(volume):
            raise ValueError("Signed volume exceeds finite arithmetic range")
        volumes.append(volume)
    bounds = (
        [
            value
            for axis in range(3)
            for value in (min(v[axis] for v in vertices), max(v[axis] for v in vertices))
        ]
        if vertices
        else None
    )
    dimensions = [bounds[i + 1] - bounds[i] for i in (0, 2, 4)] if bounds else None
    total_volume = math.fsum(volumes)
    if (dimensions and not all(math.isfinite(value) for value in dimensions)) or not math.isfinite(
        total_volume
    ):
        raise ValueError("Dimensions or aggregate volume exceed finite arithmetic range")
    return {
        "triangle_count": len(faces),
        "vertex_count": len(vertices),
        "bounds_mm": bounds,
        "dimensions_mm": dimensions,
        "signed_volume_mm3": total_volume,
        "component_count": len(components),
        "component_signed_volumes_mm3": volumes,
        "nonpositive_component_count": sum(volume <= 0 for volume in volumes),
        "boundary_edge_count": boundary,
        "nonmanifold_edge_count": nonmanifold,
        "inconsistent_edge_count": inconsistent,
        "degenerate_triangle_count": degenerate,
        "nonmanifold_vertex_count": bad_vertices,
    }


def audit_stl(path: Path) -> dict:
    """Audit actual file bytes. See module docstring for exact matching and limits."""
    result = {
        "passed": False,
        "format": "unknown",
        "triangle_count": None,
        "bounds_mm": None,
        "dimensions_mm": None,
        "signed_volume_mm3": None,
        "boundary_edge_count": None,
        "nonmanifold_edge_count": None,
        "inconsistent_edge_count": None,
        "degenerate_triangle_count": None,
        "vertex_matching": "exact decoded numeric equality; no quantization or welding",
        "coordinate_units_assumed": "mm",
        "errors": [],
        "limitations": [
            "No self-intersection, nesting, wall-thickness, strength, fit or print-process verification.",
            "Each disconnected surface shell must have positive volume; negative enclosed cavity shells are conservatively rejected.",
            "Bounds report file geometry only; intended dimensions require an external comparison.",
        ],
    }
    try:
        data = Path(path).read_bytes()
        binary_length_matches = (
            len(data) >= 84 and len(data) == 84 + 50 * struct.unpack_from("<I", data, 80)[0]
        )
        if binary_length_matches:
            result["format"] = "binary"
            triangles = _parse_binary(data)
        elif data.lstrip().startswith(b"solid") and b"\x00" not in data:
            result["format"] = "ascii"
            triangles = _parse_ascii(data)
        else:
            result["format"] = "binary"
            triangles = _parse_binary(data)
        result.update(_geometry(triangles))
    except (OSError, ValueError, OverflowError, struct.error) as exc:
        result["errors"].append(str(exc))
        return result
    if result["triangle_count"] == 0:
        result["errors"].append("STL contains no triangles")
    for key in (
        "boundary_edge_count",
        "nonmanifold_edge_count",
        "inconsistent_edge_count",
        "degenerate_triangle_count",
        "nonmanifold_vertex_count",
        "nonpositive_component_count",
    ):
        if result[key]:
            result["errors"].append(f"{key}={result[key]}")
    if result["signed_volume_mm3"] <= 0:
        result["errors"].append("Aggregate signed volume must be positive")
    result["passed"] = not result["errors"]
    return result
