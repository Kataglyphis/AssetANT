"""Finds triangles of a glTF scene that lie on each other: where two faces share a plane, the draw order picks the winner.

Usage: coplanar_faces.py [--gap METRES] [--area M2] [--width METRES] [--all] <scene.gltf|scene.glb>
       coplanar_faces.py --asset <asset dir> <directory with its files>

Every instance is measured in world space. A pair counts when both faces look the same way, lie at most --gap apart
over their common part and that part is larger than --area and wider than --width, which is 0 but for rounded scenes:
there, neighbours that meet at an edge reach over each other by a strip as long as the edge and as thin as the rounding. Faces that look at each other, a box on a floor, are hidden
by the box; --all lists them too. The exit code is 1 when a pair is found. --asset takes the scene and both limits from
the asset's coplanar.json, as pack.sh does. A scene packed by gltfpack cannot be read here: gltfpack_glb.py measured it
unpacked, and its report has to say so for exactly these bytes.
"""

import argparse
import json
import mmap
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "meshopt"))
from gltfpack_glb import read_glb, scene_nodes, sha256

COMPONENTS = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
# Cosine of the largest angle between two faces that still count as parallel, about one degree.
PARALLEL = 0.99985
NORMAL_BIN, NORMAL_SLACK = 0.25, 0.02
CHUNK = 2_000_000


def load(path):
    """(document, buffer bytes) of a .gltf with one external buffer or of a .glb."""
    if path.suffix == ".glb":
        return read_glb(path)
    doc = json.loads(path.read_text(encoding="utf-8"))
    (buffer,) = doc["buffers"]
    # Mapped, not read: the full Colosseum's 200 MB stay out of the memory the search needs.
    with (path.parent / buffer["uri"]).open("rb") as handle:
        return doc, mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ)


def accessor(doc, binary, index):
    """A writable-if-the-buffer-is view of an accessor, one row per element."""
    acc = doc["accessors"][index]
    view = doc["bufferViews"][acc["bufferView"]]
    if "EXT_meshopt_compression" in view.get("extensions", {}):
        raise ValueError("compressed meshes: unpack them with gltfpack -noq first")
    kind, width = np.dtype(COMPONENTS[acc["componentType"]]), WIDTH[acc["type"]]
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = view.get("byteStride", kind.itemsize * width)
    return np.ndarray((acc["count"], width), kind, binary, start, (stride, kind.itemsize))


class Part:
    """One drawn primitive: its names, its world matrix as rows and its triangles, their corners' order as seen in the world."""

    def __init__(self, doc, binary, node, world, prim):
        self.mesh, self.prim = node["mesh"], prim
        self.names = (node.get("name", ""), doc["materials"][prim["material"]].get("name", "") if "material" in prim else "")
        self.matrix = np.array(world).reshape(4, 4)
        count = doc["accessors"][prim["attributes"]["POSITION"]]["count"]
        faces = (accessor(doc, binary, prim["indices"]) if "indices" in prim else np.arange(count)).reshape(-1, 3)
        self.faces = faces[:, ::-1] if np.linalg.det(self.matrix[:3, :3]) < 0 else faces

    def corners(self, points):
        """World corners of every triangle, from the mesh's own points."""
        placed = points.astype(np.float64) @ self.matrix[:3, :3] + self.matrix[3, :3]
        return placed.astype(np.float32)[self.faces]


def drawn_parts(doc, binary):
    """Every primitive of the default scene, in the order a renderer draws them."""
    return [Part(doc, binary, node, world, prim) for node, world in scene_nodes(doc) if "mesh" in node
            for prim in doc["meshes"][node["mesh"]]["primitives"]]


def world_triangles(doc, binary, parts):
    """(corners as float32 (n, 3, 3), part number per triangle)."""
    ends = np.cumsum([0, *(len(part.faces) for part in parts)])
    corners, part_of = np.empty((ends[-1], 3, 3), np.float32), np.empty(ends[-1], np.int32)
    for number, part in enumerate(parts):
        rows = slice(ends[number], ends[number + 1])
        corners[rows] = part.corners(accessor(doc, binary, part.prim["attributes"]["POSITION"]))
        part_of[rows] = number
    return corners, part_of


def unit_normals(corners):
    """(unit normal as float32, twice the area) per triangle; a triangle without an area has the normal 0."""
    normals, length = np.empty((len(corners), 3), np.float32), np.empty(len(corners))
    for start in range(0, len(corners), CHUNK):
        some = corners[start:start + CHUNK].astype(np.float64)
        normal = np.cross(some[:, 1] - some[:, 0], some[:, 2] - some[:, 0])
        size = np.linalg.norm(normal, axis=1)
        normals[start:start + CHUNK] = normal / np.maximum(size, 1e-30)[:, None]
        length[start:start + CHUNK] = size
    return normals, length


def spans(low, high):
    """Row numbers repeated once per whole number in low..high of each column, and those numbers: a row's grid cells."""
    rows = np.arange(len(low))
    cells = low.copy()
    for axis in range(low.shape[1]):
        counts = high[rows, axis] - low[rows, axis] + 1
        steps = np.arange(counts.sum()) - np.repeat(np.cumsum(counts) - counts, counts)
        rows, cells = np.repeat(rows, counts), np.repeat(cells, counts, axis=0)
        cells[:, axis] += steps
    return rows, cells


def keys_of(points, normals, size, slack):
    """(triangle, key) for every grid cell and plane bin a triangle reaches; `slack` widens the bins it is put in."""
    points = points.astype(np.float64)
    low = np.floor((points.min(1) - slack) / size).astype(np.int64)
    high = np.floor((points.max(1) + slack) / size).astype(np.int64)
    rows, cells = spans(low, high)
    # The offset is measured from the cell's middle, so a small face's uncertain normal has a short lever.
    offset = np.einsum("ij,ij->i", normals[rows], points.mean(1)[rows] - (cells + 0.5) * size)
    plane = np.column_stack([normals[rows] / NORMAL_BIN, offset / size * 4])
    wide = np.array([NORMAL_SLACK / NORMAL_BIN] * 3 + [(slack / size + NORMAL_SLACK) * 4]) * (slack > 0)
    again, bins = spans(np.floor(plane - wide).astype(np.int64), np.floor(plane + wide).astype(np.int64))
    key = np.zeros(len(again), np.uint64)
    for column in (*cells[again].T, *bins.T):
        key = (key ^ column.astype(np.uint64)) * np.uint64(0x9E3779B97F4A7C15)
        key ^= key >> np.uint64(29)
    return rows[again], key


def reaching(tri, rows, size, slack, wanted):
    """keys_of for the triangles `rows`, a part at a time, without the keys that are not `wanted`."""
    found = []
    for some in np.array_split(rows, len(rows) // 500_000 + 1):
        near, keys = keys_of(tri["points"][some], tri["normals"][some], size, slack)
        keep = np.isin(keys, wanted) if wanted is not None else slice(None)
        found.append((some[near[keep]], keys[keep]))
    return tuple(np.concatenate(column) for column in zip(*found, strict=True))


def joined(left, right):
    """Index pairs (i, j) with left[i] == right[j], in chunks."""
    order = np.argsort(right, kind="stable")
    ordered = right[order]
    first, last = np.searchsorted(ordered, left, "left"), np.searchsorted(ordered, left, "right")
    counts = last - first
    ends = np.cumsum(counts)
    start = 0
    while start < len(left):
        done = ends[start - 1] if start else 0
        stop = max(int(np.searchsorted(ends, done + CHUNK, "right")), start + 1)
        some = counts[start:stop]
        rows = np.repeat(np.arange(start, stop), some)
        steps = np.arange(some.sum()) - np.repeat(np.cumsum(some) - some, some)
        yield rows, order[np.repeat(first[start:stop], some) + steps]
        start = stop


def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def clipped(subject, clip):
    """The common part of triangle pairs in 2D as (n, 9, 2) corners and their number, by Sutherland and Hodgman."""
    n = len(subject)
    poly, count = np.zeros((n, 10, 2)), np.full(n, 3)
    poly[:, :3] = subject
    turn = np.sign(cross(clip[:, 1] - clip[:, 0], clip[:, 2] - clip[:, 0]))
    every = np.arange(n)
    for side in range(3):
        a, b = clip[:, side], clip[:, (side + 1) % 3]
        inside = cross((b - a)[:, None], poly - a[:, None]) * turn[:, None]
        out, kept = np.zeros_like(poly), np.zeros(n, int)
        for corner in range(int(count.max(initial=0))):
            live = corner < count
            after = np.where(corner + 1 < count, corner + 1, 0)
            here, there = inside[:, corner], inside[every, after]
            keep = live & (here >= 0)
            out[every[keep], kept[keep]] = poly[keep, corner]
            kept += keep
            across = live & ((here >= 0) != (there >= 0))
            part = (here[across] / (here[across] - there[across]))[:, None]
            out[every[across], kept[across]] = poly[across, corner] * (1 - part) + poly[every[across], after[across]] * part
            kept += across
        poly, count = out, kept
    return poly, count


def measured(one, other):
    """Per pair the common area, its width, the largest distance over it and how far `one` lies in front on average."""
    origin = other["points"][:, :1].astype(np.float64)
    axis = np.argmax(np.abs(other["normals"]), axis=1)
    keep = np.array([[1, 2], [2, 0], [0, 1]])[axis]
    flat = [np.take_along_axis(t["points"] - origin, keep[:, None, :], 2) for t in (one, other)]
    poly, count = clipped(*flat)
    every = np.arange(len(count))
    used = np.arange(poly.shape[1]) < count[:, None]
    area = np.zeros(len(count))
    for corner in range(poly.shape[1]):
        after = np.where(corner + 1 < count, corner + 1, 0)
        area += np.where(corner < count, cross(poly[:, corner], poly[every, after]), 0.0)
    slope = other["normals"][every, axis]
    height = np.zeros(used.shape)
    for t, sign in ((one, 1), (other, -1)):
        rest = np.einsum("ij,ij->i", t["normals"], t["points"][:, 0] - origin[:, 0])
        sides = np.take_along_axis(t["normals"], keep, 1)
        height += sign * (rest[:, None] - np.einsum("ij,ikj->ik", sides, poly)) / t["normals"][every, axis][:, None]
    height = np.where(used, height * slope[:, None], 0.0)
    # Measured from one corner, the length is at least half the longest one, so a width is never taken for too small.
    long = np.where(used, np.linalg.norm(poly - poly[:, :1], axis=2), 0.0).max(1)
    common = np.abs(area / 2 / slope)
    return common, common / np.maximum(long, 1e-30), np.abs(height).max(1), height.sum(1) / np.maximum(count, 1)


def tested(tri, a, b, gap, area, width):
    """The pairs among (a, b) that overlap on one plane, as rows for `overlapping`, the earlier triangle first."""
    a, b = np.minimum(a, b), np.maximum(a, b)
    keep = (a != b) & (np.einsum("ij,ij->i", tri["normals"][a], tri["normals"][b]) > PARALLEL)
    a, b = a[keep], b[keep]
    first, second = tri["points"][a], tri["points"][b]
    keep = np.all((first.min(1) <= second.max(1) + gap) & (second.min(1) <= first.max(1) + gap), axis=1)
    a, b = a[keep], b[keep]
    one, other = ({key: value[rows] for key, value in tri.items()} for rows in (a, b))
    common, wide, apart, front = measured(one, other)
    keep = (common > area) & (wide > width) & (apart <= gap)
    rows = np.column_stack([tri["id"][a], tri["id"][b], common, apart, one["facing"] == other["facing"],
                            front * one["facing"]])
    return rows[keep]


def overlapping(corners, gap, area, moved=None, width=0.0):
    """Triangle pairs on one plane: (first, second, common area, gap, whether they face the same way, how far the first is in front).

    With `moved`, a flag per triangle, only pairs near a moved triangle are looked for.
    """
    normals, length = unit_normals(corners)
    solid = np.flatnonzero(length > 2 * area)
    points, normals = corners[solid], normals[solid]
    # One sign for both sides of a plane: the largest component is positive.
    facing = np.sign(np.take_along_axis(normals, np.argmax(np.abs(normals), 1)[:, None], 1)[:, 0])
    tri = {"points": points, "normals": normals * facing[:, None], "facing": facing, "id": solid}
    # Cells grow by four; a triangle belongs to the level whose cell holds it.
    level = np.maximum(np.ceil(np.log2(np.maximum(np.ptp(points, axis=1).max(1), 0.02)) / 2), -2).astype(int)
    found = [np.zeros((0, 6))]
    for step in np.unique(level):
        size = 4.0**step
        big_rows, big_keys = reaching(tri, np.flatnonzero(level == step), size, 0.0, None)
        small_rows, small_keys = reaching(tri, np.flatnonzero(level <= step), size, gap, big_keys)
        if moved is not None:
            hot = np.concatenate([big_keys[moved[solid[big_rows]]], small_keys[moved[solid[small_rows]]]])
            keep = np.isin(small_keys, hot)
            small_rows, small_keys = small_rows[keep], small_keys[keep]
        for a, b in joined(small_keys, big_keys):
            found.append(tested(tri, small_rows[a], big_rows[b], gap, area, width))
    rows = np.concatenate(found)
    _, first = np.unique(rows[:, 0] * len(corners) + rows[:, 1], return_index=True)
    return rows[first]


def groups(pairs, part_of, parts):
    """{(part, part, same way): [pairs, square metres, largest gap in metres]}, the largest area first."""
    table = {}
    for a, b, area, gap, same in pairs[:, :5]:
        ends = sorted(parts[part_of[int(t)]].names for t in (a, b))
        row = table.setdefault((*ends, bool(same)), [0, 0.0, 0.0])
        row[0], row[1], row[2] = row[0] + 1, row[1] + area, max(row[2], gap)
    return dict(sorted(table.items(), key=lambda item: -item[1][1]))


def same_way_pairs(scene, gap, area, width=0.0, everything=False):
    """The scene's coplanar pairs, each group of them printed."""
    doc, binary = load(scene)
    parts = drawn_parts(doc, binary)
    corners, part_of = world_triangles(doc, binary, parts)
    pairs = overlapping(corners, gap, area, width=width)
    if not everything:
        pairs = pairs[pairs[:, 4] == 1]
    for (one, other, same), (count, common, apart) in groups(pairs, part_of, parts).items():
        way = "same way" if same else "opposite"
        print(f"{way}: {'/'.join(one)} on {'/'.join(other)}: {count} pairs, {common:.4f} m2, up to {apart * 1e3:.3f} mm apart")
    print(f"{scene.name}: {len(corners)} triangles, {len(pairs)} coplanar pairs", flush=True)
    return len(pairs)


def asset_pairs(asset_dir, files):
    """The coplanar pairs of a built asset, from its packing report where the meshes are compressed."""
    config = json.loads((asset_dir / "coplanar.json").read_text(encoding="utf-8"))
    scene, packed = files / config["scene"], files / "gltfpack-report.json"
    if not packed.is_file():
        return same_way_pairs(scene, config["gap"], config["area"])
    report = json.loads(packed.read_text(encoding="utf-8"))
    if report.get("glb_sha256") != sha256(scene) or "coplanar_pairs" not in report:
        raise ValueError(f"{packed} does not say how many coplanar pairs {scene.name} has")
    print(f"{scene.name}: {report['coplanar_pairs']} coplanar pairs, as gltfpack_glb.py measured")
    return report["coplanar_pairs"]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--gap", type=float, default=0.001)
    parser.add_argument("--area", type=float, default=1e-4)
    parser.add_argument("--width", type=float, default=0.0)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--asset", type=Path)
    parser.add_argument("scene", type=Path)
    args = parser.parse_args(argv)
    try:
        found = (asset_pairs(args.asset, args.scene) if args.asset
                 else same_way_pairs(args.scene, args.gap, args.area, args.width, args.all))
    except ValueError as error:
        sys.exit(str(error))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
