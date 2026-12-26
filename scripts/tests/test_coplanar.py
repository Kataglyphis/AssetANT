"""Faces on one plane: found, moved apart with little change, and refused by the check when they come back."""

import contextlib
import hashlib
import io
import json
import pathlib
import sys
import tempfile
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "coplanar"), str(ROOT / "meshopt")]
import coplanar_faces as finder
import separate_faces as separator
from gltfpack_glb import read_glb, write_glb

CONFIG = {"gap": 0.001, "area": 1e-4, "step": 0.005}
FACES = ((0, 1, 1), (0, -1, 1), (1, 1, 1), (1, -1, 1), (2, 1, 1), (2, -1, 1))


def box(low, high):
    """A closed box's 24 vertices, normals and UVs, and its 12 triangles, wound outwards."""
    points, normals, faces = [], [], []
    low, high = np.array(low, float), np.array(high, float)
    for axis, sign, _ in FACES:
        u, v = np.eye(3)[(axis + 1) % 3], np.eye(3)[(axis + 2) % 3]
        normal = np.eye(3)[axis] * sign
        ring = [(0, 0), (1, 0), (1, 1), (0, 1)][:: sign]
        base = len(points)
        for a, b in ring:
            corner = a * u + b * v + (np.eye(3)[axis] if sign > 0 else 0)
            points.append(low + corner * (high - low))
            normals.append(normal)
        faces += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    points = np.array(points, np.float32)
    return points, np.array(normals, np.float32), points[:, [0, 2]].copy(), np.array(faces, np.uint16)


def scene(*meshes, nodes=None):
    """(document, buffer) of one node per mesh; a mesh is (material, box, box, ...)."""
    doc: dict = {"asset": {"version": "2.0"}, "scene": 0, "materials": [{"name": "Stone"}, {"name": "Wood"}],
           "accessors": [], "bufferViews": [], "meshes": [], "buffers": [{"byteLength": 0}]}
    binary = b""

    def add(rows, kind, component):
        nonlocal binary
        doc["bufferViews"].append({"buffer": 0, "byteOffset": len(binary), "byteLength": rows.nbytes})
        doc["accessors"].append({"bufferView": len(doc["bufferViews"]) - 1, "componentType": component, "type": kind,
                                 "count": len(rows)})
        binary += rows.tobytes() + b"\0" * (-rows.nbytes % 4)
        return len(doc["accessors"]) - 1

    for material, *boxes in meshes:
        points, normals, uvs, faces = zip(*boxes, strict=True)
        start = np.cumsum([0, *map(len, points)])
        attributes = {"POSITION": add(np.concatenate(points), "VEC3", 5126)}
        acc = doc["accessors"][-1]
        acc["min"], acc["max"] = np.concatenate(points).min(0).tolist(), np.concatenate(points).max(0).tolist()
        attributes |= {"NORMAL": add(np.concatenate(normals), "VEC3", 5126), "TEXCOORD_0": add(np.concatenate(uvs), "VEC2", 5126)}
        rows = np.concatenate([f + s for f, s in zip(faces, start, strict=False)]).astype(np.uint16).reshape(-1, 1)
        doc["meshes"].append({"primitives": [{"attributes": attributes, "indices": add(rows, "SCALAR", 5123), "material": material}]})
    doc["nodes"] = nodes or [{"mesh": i, "name": f"Mesh_{i}"} for i in range(len(meshes))]
    doc["scenes"] = [{"nodes": list(range(len(doc["nodes"])))}]
    doc["buffers"][0]["byteLength"] = len(binary)
    return doc, binary


def pairs_of(doc, binary, same_way=True):
    corners, _ = finder.world_triangles(doc, binary, finder.drawn_parts(doc, binary))
    pairs = finder.overlapping(corners, CONFIG["gap"], CONFIG["area"])
    return pairs[pairs[:, 4] == same_way]


def points_of(doc, binary, mesh):
    prim = doc["meshes"][mesh]["primitives"][0]
    return np.array(finder.accessor(doc, binary, prim["attributes"]["POSITION"]))


def separated(doc, binary):
    with contextlib.redirect_stdout(io.StringIO()):
        return separator.separate(doc, binary, CONFIG)


class Finder(unittest.TestCase):
    def test_the_common_part_of_two_tops_is_measured(self) -> None:
        pairs = pairs_of(*scene((0, box((0, 0, 0), (2, 1, 2))), (1, box((1, 0.5, 1), (3, 1, 3)))))
        self.assertAlmostEqual(pairs[:, 2].sum(), 1.0, places=5)
        self.assertLess(pairs[:, 3].max(), 1e-6)

    def test_a_box_on_a_box_or_beside_it_is_no_pair(self) -> None:
        stacked = scene((0, box((0, 0, 0), (1, 1, 1))), (1, box((0, 1, 0), (1, 2, 1))))
        self.assertEqual(len(pairs_of(*stacked)), 0)
        self.assertGreater(len(pairs_of(*stacked, same_way=False)), 0)
        # Side by side the tops share an edge and no area.
        beside = scene((0, box((0, 0, 0), (1, 1, 1))), (1, box((1, 0, 0), (2, 1, 1))))
        tops = pairs_of(*beside)
        self.assertEqual(len(tops), 0)

    def test_the_gap_decides(self) -> None:
        for lift, count in ((0.0009, 1), (0.0011, 0)):
            doc, binary = scene((0, box((0, 0, 0), (1, 1, 1))), (1, box((0.2, 0.5, 0.2), (0.8, 1 + lift, 0.8))))
            self.assertEqual(len(pairs_of(doc, binary)) > 0, count == 1, lift)

    def test_a_strip_as_thin_as_the_rounding_is_a_joint_and_a_wider_one_a_pair(self) -> None:
        for reach, found in ((0.0004, False), (0.0025, True)):
            doc, binary = scene((0, box((0, 0, 0), (1, 1, 5))), (1, box((1 - reach, 0, 0), (2, 1, 5))))
            corners, _ = finder.world_triangles(doc, binary, finder.drawn_parts(doc, binary))
            pairs = finder.overlapping(corners, CONFIG["gap"], CONFIG["area"], width=0.001)
            tops = pairs[(pairs[:, 4] == 1) & (pairs[:, 2] > 0.001)]
            self.assertEqual(len(tops) > 0, found, reach)
            self.assertGreater(len(pairs_of(doc, binary)), 0, "without a width both are found")

    def test_a_small_face_on_a_far_corner_of_a_huge_one_is_found(self) -> None:
        # An 8 km ground and a 5 cm tile 300 m from its middle, turned against it.
        ground = scene((0, box((-4000, -1, -4000), (4000, 0, 4000))), (1, box((0, -0.04, 0), (0.05, 0, 0.05))),
                       nodes=[{"mesh": 0}, {"mesh": 1, "translation": [300, 0, 20], "rotation": [0, 0.38268343, 0, 0.92387953]}])
        self.assertAlmostEqual(pairs_of(*ground)[:, 2].sum(), 0.05 * 0.05, places=6)


class Separator(unittest.TestCase):
    def test_the_face_drawn_first_sinks_and_nothing_else_moves(self) -> None:
        doc, binary = scene((0, box((0, 0, 0), (2, 1, 2))), (1, box((1, 0.5, 1), (3, 1, 3))))
        after, data, report = separated(doc, binary)
        self.assertEqual(len(pairs_of(after, data)), 0)
        self.assertTrue(np.array_equal(points_of(doc, binary, 1), points_of(after, data, 1)), "the winner stays")
        change = points_of(after, data, 0) - points_of(doc, binary, 0)
        top = points_of(doc, binary, 0)[:, 1] == 1
        np.testing.assert_allclose(change[top], [[0, -0.005, 0]] * top.sum(), atol=3e-4)
        self.assertFalse(change[~top].any(), "the bottom stays")
        self.assertEqual(report["triangles"], 24)
        self.assertLess(report["farthest_mm"], 5.01)
        for name in ("NORMAL", "TEXCOORD_0"):
            before, now = (np.array(finder.accessor(d, b, d["meshes"][0]["primitives"][0]["attributes"][name]))
                           for d, b in ((doc, binary), (after, data)))
            self.assertTrue(np.array_equal(before, now), name)
        self.assertEqual(after["accessors"][0]["max"][1], points_of(after, data, 0)[:, 1].max(), "the bounds follow")

    def test_a_face_already_in_front_stays_in_front(self) -> None:
        # The first box is half a millimetre higher, so it shows today although the other is drawn after it.
        doc, binary = scene((0, box((0, 0, 0), (2, 1.0005, 2))), (1, box((1, 0.5, 1), (3, 1, 3))))
        after, data, _ = separated(doc, binary)
        self.assertEqual(len(pairs_of(after, data)), 0)
        self.assertTrue(np.array_equal(points_of(doc, binary, 0), points_of(after, data, 0)))

    def test_a_row_of_one_material_stays_shallow_and_two_materials_keep_their_order(self) -> None:
        row = [box((i, 0, 0), (i + 1.5, 1, 1 + 0.1 * i)) for i in range(8)]
        *_, report = separated(*scene((0, *row)))
        self.assertLess(report["farthest_mm"], 15.1)
        after, data, _ = separated(*scene((0, row[0]), (1, row[1]), (0, row[2])))
        tops = [points_of(after, data, mesh)[:, 1].max() for mesh in range(3)]
        self.assertEqual(tops, sorted(tops))
        self.assertGreater(tops[1] - tops[0], 0.004)

    def test_two_boxes_of_one_mesh_that_share_corners_part(self) -> None:
        # The same corner, normal and UV twice: the exporter writes one vertex for both boxes.
        points, normals, uvs, faces = box((0, 0, 0), (1, 1, 1))
        doc, binary = scene((0, (points, normals, uvs, np.concatenate([faces, faces]))))
        after, data, _ = separated(doc, binary)
        self.assertEqual(len(pairs_of(after, data)), 0)
        self.assertGreater(len(points_of(after, data, 0)), len(points))

    def test_a_scaled_and_mirrored_node_moves_by_the_same_length_in_the_world(self) -> None:
        nodes = [{"mesh": 0, "scale": [-10, 10, 10]}, {"mesh": 1}]
        doc, binary = scene((0, box((-0.2, 0, 0), (0, 0.1, 0.2))), (1, box((1, 0.5, 1), (3, 1, 3))), nodes=nodes)
        after, data, _ = separated(doc, binary)
        self.assertEqual(len(pairs_of(after, data)), 0)
        self.assertAlmostEqual(points_of(after, data, 0)[:, 1].max(), 0.0995, places=4)

    def test_a_shared_index_list_is_copied_before_it_changes(self) -> None:
        doc, binary = scene((0, box((0, 0, 0), (2, 1, 2))), (1, box((1, 0.5, 1), (3, 1, 3))))
        first, second = (mesh["primitives"][0] for mesh in doc["meshes"])
        second["indices"] = first["indices"]
        after, data, _ = separated(doc, binary)
        used = [mesh["primitives"][0]["indices"] for mesh in after["meshes"]]
        self.assertEqual(len(set(used)), 2)
        self.assertEqual(len(pairs_of(after, data)), 0)

    def test_a_mesh_drawn_twice_is_refused(self) -> None:
        nodes = [{"mesh": 0}, {"mesh": 0, "translation": [9, 0, 0]}, {"mesh": 1}]
        with self.assertRaisesRegex(ValueError, "several places"):
            separated(*scene((0, box((0, 0, 0), (2, 1, 2))), (1, box((1, 0.5, 1), (3, 1, 3))), nodes=nodes))


class Convert(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)
        self.asset, self.source, self.out = self.root / "Thing", self.root / "in" / "Old", self.root / "out"
        self.asset.mkdir()
        self.source.mkdir(parents=True)
        self.sha = hashlib.sha256(b"archive").hexdigest()
        (self.asset / "source.lock").write_text(f"{self.sha}  Old.tar.xz  https://example.org/Old.tar.xz\n")
        (self.asset / "coplanar.json").write_text(json.dumps({"scene": "Old.glb", **CONFIG}))
        (self.source / ".assetant-sha256").write_text(self.sha + "\n")
        (self.source / "ATTRIBUTION.txt").write_text("old credit")
        (self.source / "kept.json").write_text("{}")
        write_glb(self.source / "Old.glb", *scene((0, box((0, 0, 0), (2, 1, 2))), (1, box((1, 0.5, 1), (3, 1, 3)))))

    def check(self, files):
        with contextlib.redirect_stdout(io.StringIO()):
            return finder.main(["--asset", str(self.asset), str(files)])

    def test_the_source_fails_the_check_and_the_output_passes(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            separator.convert(self.root / "in", self.asset, self.out)
        self.assertEqual(self.check(self.source), 1)
        self.assertEqual(self.check(self.out), 0)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["Old.glb", "coplanar-report.json", "kept.json"])
        self.assertEqual(len(pairs_of(*read_glb(self.out / "Old.glb"))), 0)

    def test_an_input_that_is_not_the_locked_archive_is_refused(self) -> None:
        (self.source / ".assetant-sha256").write_text("0" * 64 + "\n")
        with self.assertRaisesRegex(ValueError, "was not extracted"):
            separator.convert(self.root / "in", self.asset, self.out)

    def test_a_packed_scene_passes_only_with_a_report_about_its_own_bytes(self) -> None:
        packed = self.root / "packed"
        packed.mkdir()
        (packed / "Old.glb").write_bytes(b"packed")
        for sha, extra, verdict in ((hashlib.sha256(b"packed").hexdigest(), {"coplanar_pairs": 0}, 0),
                                    (hashlib.sha256(b"packed").hexdigest(), {}, None), ("0" * 64, {"coplanar_pairs": 0}, None)):
            (packed / "gltfpack-report.json").write_text(json.dumps({"glb_sha256": sha, **extra}))
            if verdict is None:
                with self.assertRaises(SystemExit):
                    self.check(packed)
            else:
                self.assertEqual(self.check(packed), verdict)


if __name__ == "__main__":
    unittest.main()
