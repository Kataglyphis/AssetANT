"""Moves faces that lie on each other apart, so that no draw order decides which one shows.

Usage: separate_faces.py <inputs dir> <asset dir> <out dir>

<inputs dir> holds the archive the asset's source.lock names, as the hub's fetch-data-lock.py extracts it. <asset dir>
is assets/<name>, whose coplanar.json holds the scene's file name, the gap in metres that counts as one plane, the
smallest common area and the step faces are moved by. Of two faces the one in front stays; on one plane the one drawn
last, which a renderer with a less-or-equal depth test shows. The other sinks into its body, its neighbours stretching
with it. Textures, materials, nodes, UVs and normals stay.
"""

import copy
import json
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent / "meshopt")]
from coplanar_faces import PARALLEL, accessor, drawn_parts, groups, load, overlapping, unit_normals, world_triangles
from gltfpack_glb import STAMP, read_lock, sha256, write_glb

ROUNDS = 12
# Below this distance two faces are on one plane and the draw order says which one shows.
LEVEL = 1e-4
WELD = 1e-4
# A step is a small share of the common part's size, so a hand moves less than a floor; never under two gaps.
SHARE = 0.05


def joined_labels(count, a, b):
    """A label per item, the same for all that the links a[i]-b[i] connect."""
    label = np.arange(count)
    while True:
        one, other = label[a], label[b]
        if np.array_equal(one, other):
            return label
        least = np.minimum(one, other)
        np.minimum.at(label, one, least)
        np.minimum.at(label, other, least)
        while not np.array_equal(label, label[label]):
            label = label[label]


class Surface:
    """One part's triangles: `patch`, the flat piece each belongs to, and `joint`, each corner's place on its closed body."""

    def __init__(self, corners, offset):
        _, place = np.unique(np.round(corners.reshape(-1, 3) / WELD).astype(np.int64), axis=0, return_inverse=True)
        place = place.reshape(-1, 3)
        count = len(place)
        start, end = place.reshape(-1), np.roll(place, -1, axis=1).reshape(-1)
        low, high = np.minimum(start, end), np.maximum(start, end)
        order = np.lexsort((start > end, high, low))
        edge = low[order] * (place.max() + 1) + high[order]
        _, first, uses = np.unique(edge, return_index=True, return_counts=True)
        # Two bodies that touch share an edge four times; only an edge of exactly two triangles is a body's own.
        own = first[uses == 2]
        a, b = order[own] // 3, order[own + 1] // 3
        self.normal, _ = unit_normals(corners)
        body = joined_labels(count, a, b)
        flat = np.einsum("ij,ij->i", self.normal[a], self.normal[b]) > PARALLEL
        self.patch = joined_labels(count, a[flat], b[flat]) + offset
        _, joint = np.unique(np.repeat(body, 3) * (place.max() + 1) + start, return_inverse=True)
        self.joint = joint.reshape(-1, 3).astype(np.int32)


def orders(pairs, patch, material):
    """(winner, loser, common area, whether the winner has to be the one in front) per pair of flat pieces."""
    ends = patch[pairs[:, :2].astype(np.int64)]
    if np.any(ends[:, 0] == ends[:, 1]):
        raise ValueError("a flat piece overlaps itself")
    # The two pieces of a pair in one order, with the front's sign to match.
    turned = ends[:, 0] > ends[:, 1]
    front = np.where(turned, -pairs[:, 5], pairs[:, 5])
    links, which = np.unique(np.sort(ends, axis=1), axis=0, return_inverse=True)
    which = which.reshape(-1)
    area = np.bincount(which, pairs[:, 2])
    front = np.bincount(which, pairs[:, 2] * front) / area
    # Piece numbers follow the draw order, so on one plane the higher number is drawn last.
    first_wins = front > LEVEL
    winner = np.where(first_wins, links[:, 0], links[:, 1])
    loser = np.where(first_wins, links[:, 1], links[:, 0])
    # Of two faces of one material on one plane either may show; that keeps a row of overlapping blocks shallow.
    strict = (np.abs(front) > LEVEL) | (material[winner] != material[loser])
    return winner.tolist(), loser.tolist(), area, strict.tolist()


def depths(pairs, patch, material, step, gap):
    """{piece: metres it has to sink}: the least that puts it behind, or for one material just apart from, those it lies on."""
    winners, losers, area, strict = orders(pairs, patch, material)
    apart = np.clip(SHARE * np.sqrt(area), 2 * gap, step).tolist()
    above, below, waiting = {}, {}, dict.fromkeys(winners + losers, 0)
    for link, (winner, loser) in enumerate(zip(winners, losers, strict=True)):
        above.setdefault(loser, []).append(link)
        below.setdefault(winner, []).append(loser)
        waiting[loser] += 1
    sink, ready = {}, sorted(p for p, count in waiting.items() if not count)
    while ready:
        piece = ready.pop()
        links = above.get(piece, [])
        depth = max((sink[winners[i]] + apart[i] for i in links if strict[i]), default=0.0)
        for i in sorted((i for i in links if not strict[i]), key=lambda i: sink[winners[i]]):
            if abs(depth - sink[winners[i]]) < apart[i] - 1e-9:
                depth = sink[winners[i]] + apart[i]
        sink[piece] = depth
        for loser in below.get(piece, []):
            waiting[loser] -= 1
            if not waiting[loser]:
                ready.append(loser)
    if len(sink) != len(waiting):
        raise ValueError("faces lie on each other in a circle")
    return {piece: depth for piece, depth in sink.items() if depth > 0}


def small_steps(pairs, patch, material, corners, step, gap):
    """{piece: metres it has to sink} with the smaller piece of each pair moving, outwards when it is the one in front.

    A floor that sinks from one foot meets the next, so once the large pieces lie apart only small ones still move.
    """
    winners, losers, area, _ = orders(pairs, patch, material)
    apart = np.clip(SHARE * np.sqrt(area), 2 * gap, step).tolist()
    size = unit_normals(corners)[1] / 2
    known = patch >= 0
    piece_size = np.bincount(patch[known], size[known])
    sink = {}
    for winner, loser, need in zip(winners, losers, apart, strict=True):
        piece, depth = (winner, -need) if piece_size[winner] < piece_size[loser] else (loser, need)
        if abs(depth) > abs(sink.get(piece, 0.0)):
            sink[piece] = depth
    return sink


def corner_moves(surface, sink):
    """World displacement of every corner (n, 3, 3): each touched flat piece sinks by its depth, the others stay in plane."""
    want = np.array([sink.get(p, 0.0) for p in np.unique(surface.patch)])[
        np.unique(surface.patch, return_inverse=True)[1]]
    joint = surface.joint.reshape(-1)
    touched = np.zeros(joint.max() + 1, bool)
    touched[joint[np.repeat(want != 0, 3)]] = True
    rows = np.flatnonzero(touched[joint])
    # A flat piece counts once at a joint, however many triangles it has there.
    _, once = np.unique(joint[rows] * (surface.patch.max() + 1) + np.repeat(surface.patch, 3)[rows], return_index=True)
    rows = rows[once]
    normal, depth = surface.normal[rows // 3].astype(np.float64), want[rows // 3]
    left, right = np.zeros((len(touched), 3, 3)), np.zeros((len(touched), 3))
    np.add.at(left, joint[rows], normal[:, :, None] * normal[:, None, :])
    np.add.at(right, joint[rows], -depth[:, None] * normal)
    # The small weight on the diagonal keeps a corner between two nearly parallel faces from sliding far along them.
    move = np.zeros((len(touched), 3))
    move[touched] = np.linalg.solve(left[touched] + 0.05 * np.eye(3), right[touched][:, :, None])[:, :, 0]
    return move[joint].reshape(-1, 3, 3)


def moved_primitive(doc, binary, part, move):
    """{accessor: rows} of a primitive after its corners moved; a vertex two bodies share is split when they part."""
    local = move.reshape(-1, 3) @ np.linalg.inv(part.matrix[:3, :3])
    vertex = part.faces.reshape(-1).astype(np.int64)
    count = doc["accessors"][part.prim["attributes"]["POSITION"]]["count"]
    # Rounded to a nanometre: equal moves of one vertex are one vertex.
    keys = np.column_stack([vertex, np.round(local * 1e9).astype(np.int64)])
    rows, first, slot = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    new = np.flatnonzero(np.concatenate([[False], rows[1:, 0] == rows[:-1, 0]]))
    target = rows[:, 0].copy()
    target[new] = count + np.arange(len(new))
    source = np.concatenate([np.arange(count), rows[new, 0]])
    out = {index: np.array(accessor(doc, binary, index))[source] for index in part.prim["attributes"].values()}
    points = out[part.prim["attributes"]["POSITION"]].astype(np.float64)
    points[target] += local[first]
    out[part.prim["attributes"]["POSITION"]] = points.astype(np.float32)
    faces = target[slot.reshape(-1)].reshape(-1, 3)
    if np.linalg.det(part.matrix[:3, :3]) < 0:
        faces = faces[:, ::-1]
    out[part.prim["indices"]] = faces.reshape(-1, 1)
    return out


def rewritten(doc, binary, changed):
    """The document and buffer with the accessors `changed` replaced, every other byte range copied."""
    doc = copy.deepcopy(doc)
    fresh = {}
    for index, rows in changed.items():
        acc = doc["accessors"][index]
        if acc["type"] == "SCALAR":
            wide = rows.max() > 65534
            acc["componentType"] = 5125 if wide else acc["componentType"]
            rows = rows.astype(np.uint32 if acc["componentType"] == 5125 else np.uint16)
        for key, value in (("min", rows.min(0)), ("max", rows.max(0))):
            if key in acc:
                acc[key] = [float(v) for v in value]
        acc["count"] = len(rows)
        fresh[acc["bufferView"]] = rows.tobytes()
    out, size, old = [], 0, memoryview(binary)
    for index, view in enumerate(doc["bufferViews"]):
        start = view.get("byteOffset", 0)
        data = fresh.get(index, old[start:start + view["byteLength"]])
        view["byteOffset"], view["byteLength"] = size, len(data)
        out += [data, b"\0" * (-len(data) % 4)]
        size += len(data) + len(out[-1])
    doc["buffers"][0]["byteLength"] = size
    return doc, b"".join(out)


def unshared(doc):
    """The document with an accessor and a buffer view per use: the exporter lets equal index lists share one."""
    doc = copy.deepcopy(doc)
    accessors, views = doc["accessors"], doc["bufferViews"]
    if len({acc["bufferView"] for acc in accessors}) != len(accessors):
        raise ValueError("accessors share a buffer view")
    if any(prim.get("targets") for mesh in doc["meshes"] for prim in mesh["primitives"]) or doc.get("animations") or doc.get("skins"):
        raise ValueError("a scene that moves is not handled")
    if any("indices" not in prim for mesh in doc["meshes"] for prim in mesh["primitives"]):
        raise ValueError("a mesh without an index list is not handled")
    seen = set()
    for prim in (prim for mesh in doc["meshes"] for prim in mesh["primitives"]):
        for table, key in [(prim, "indices"), *((prim["attributes"], name) for name in prim["attributes"])]:
            if table[key] in seen:
                views.append(dict(views[accessors[table[key]]["bufferView"]]))
                accessors.append(accessors[table[key]] | {"bufferView": len(views) - 1})
                table[key] = len(accessors) - 1
            seen.add(table[key])
    return doc


def farthest(before, after):
    """How far any corner is from where it was, in metres; both scenes have the same triangles in the same order."""
    pairs = zip(drawn_parts(*before), drawn_parts(*after), strict=True)
    return max(float(np.linalg.norm(new.corners(accessor(*after, new.prim["attributes"]["POSITION"])).astype(np.float64)
                                    - old.corners(accessor(*before, old.prim["attributes"]["POSITION"])), axis=2).max())
               for old, new in pairs)


def separate(doc, binary, config):
    """(document, buffer, report) of the scene with no two faces on one plane."""
    doc = unshared(doc)
    parts = drawn_parts(doc, binary)
    before = doc, binary
    drawn = [part.mesh for part in parts]
    material = np.array([part.prim.get("material", -1) for part in parts])
    moved, rounds, first_groups = None, [], None
    for _ in range(ROUNDS):
        corners, part_of = world_triangles(doc, binary, parts)
        pairs = overlapping(corners, config["gap"], config["area"], moved)
        pairs = pairs[pairs[:, 4] == 1]
        table = groups(pairs, part_of, parts)
        first_groups = first_groups or table
        if not len(pairs):
            found = [{"faces": "/".join(one), "on": "/".join(other), "pairs": count, "square_metres": round(area, 4)}
                     for (one, other, _), (count, area, _) in first_groups.items()]
            far = round(farthest(before, (doc, binary)) * 1e3, 3)
            return doc, binary, {"config": config, "triangles": len(corners), "farthest_mm": far, "rounds": rounds, "found": found}
        patch, surfaces = np.full(len(corners), -1, np.int64), {}
        for number in np.unique(part_of[pairs[:, :2].astype(np.int64)]).tolist():
            if drawn.count(parts[number].mesh) != len(doc["meshes"][parts[number].mesh]["primitives"]):
                raise ValueError(f"{parts[number].names} is drawn at several places")
            rows = np.flatnonzero(part_of == number)
            surfaces[number] = surface = Surface(corners[rows], int(rows[0]))
            patch[rows] = surface.patch
        if rounds:
            sink = small_steps(pairs, patch, material[part_of], corners, config["step"], config["gap"])
        else:
            sink = depths(pairs, patch, material[part_of], config["step"], config["gap"])
        moved, changed = np.zeros(len(corners), bool), {}
        for number, surface in surfaces.items():
            if any(p in sink for p in np.unique(surface.patch).tolist()):
                move = corner_moves(surface, sink)
                moved[part_of == number] = np.any(move != 0, axis=(1, 2))
                changed |= moved_primitive(doc, binary, parts[number], move)
        rounds.append({"pairs": len(pairs), "square_metres": round(float(pairs[:, 2].sum()), 3), "pieces_moved": len(sink),
                       "deepest_mm": round(max(map(abs, sink.values())) * 1e3, 3), "triangles_touched": int(moved.sum())})
        print(json.dumps(rounds[-1]), flush=True)
        doc, binary = rewritten(doc, binary, changed)
        # Freed before the next search, which needs the most memory.
        del surfaces, changed, corners, pairs, patch
        parts = drawn_parts(doc, binary)
    raise ValueError(f"{rounds[-1]['pairs']} pairs were still found in round {ROUNDS}")


def convert(inputs, asset_dir, out):
    config = json.loads((asset_dir / "coplanar.json").read_text(encoding="utf-8"))
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"{out} is not empty")
    (source_file, source_sha), = read_lock(asset_dir / "source.lock").items()
    source = inputs / source_file.removesuffix(".tar.xz")
    stamp = (source / STAMP).read_text(encoding="utf-8").split()[0] if (source / STAMP).is_file() else None
    if stamp != source_sha:
        raise ValueError(f"{source} was not extracted from source.lock's {source_file} (stamp {stamp})")
    scene = source / config["scene"]
    doc, binary, report = separate(*load(scene), {key: config[key] for key in ("gap", "area", "step")})
    # pack.sh writes both again for the new version.
    shutil.copytree(source, out, dirs_exist_ok=True, ignore=shutil.ignore_patterns("ATTRIBUTION.txt", "LICENSES", STAMP))
    write_scene(out / config["scene"], doc, binary)
    report = {"source": source_file, "source_sha256": source_sha, "scene": config["scene"],
              "source_scene_sha256": sha256(scene), "scene_sha256": sha256(out / config["scene"]), **report}
    (out / "coplanar-report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(f"{out / config['scene']}: {len(report['rounds'])} rounds", flush=True)


def write_scene(path, doc, binary):
    """The scene as its source has it: one .glb, or a .gltf in compact JSON beside its buffer."""
    if path.suffix == ".glb":
        write_glb(path, doc, binary)
        return
    (path.parent / doc["buffers"][0]["uri"]).write_bytes(binary)
    path.write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")


def main(argv):
    if len(argv) != 4:
        sys.exit(__doc__)
    try:
        convert(Path(argv[1]), Path(argv[2]), Path(argv[3]))
    except ValueError as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main(sys.argv)
