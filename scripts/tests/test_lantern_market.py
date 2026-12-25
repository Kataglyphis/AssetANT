"""The generated market: a file a loader takes, lights that shine, cameras that look where scene.json says."""

import importlib.util
import json
import math
import pathlib
import struct
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("lantern_market", ROOT / "scripts/lanterns/lantern_market.py")
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load the generator")
MARKET = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MARKET)

SCENE = json.loads((ROOT / "assets/LanternMarket/scene.json").read_text(encoding="utf-8"))
# The renderers' limits (OxidANT's shaders/common/limits.slang).
MAX_LIGHTS, LIGHTS_A_TILE = 256, 32


def small_scene() -> dict:
    return SCENE | {"cobbles": SCENE["cobbles"] | {"size": 64}}


def turned(rotation: list[float], v: np.ndarray) -> np.ndarray:
    axis, w = np.array(rotation[:3]), rotation[3]
    return v + 2.0 * np.cross(axis, np.cross(axis, v) + w * v)


class LanternMarketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw = MARKET.build(small_scene()).pack()
        length = struct.unpack_from("<I", cls.raw, 12)[0]
        cls.doc = json.loads(cls.raw[20 : 20 + length])
        cls.bin = cls.raw[28 + length :]

    def rows(self, index: int) -> np.ndarray:
        accessor = self.doc["accessors"][index]
        view = self.doc["bufferViews"][accessor["bufferView"]]
        data = self.bin[view["byteOffset"] : view["byteOffset"] + view["byteLength"]]
        rows = np.frombuffer(data, "<u4" if accessor["componentType"] == MARKET.UINT else "<f4")
        return rows if accessor["type"] == "SCALAR" else rows.reshape(accessor["count"], -1)

    def lamps(self) -> list[tuple[dict, dict]]:
        lights = self.doc["extensions"]["KHR_lights_punctual"]["lights"]
        named = [(n, n.get("extensions", {}).get("KHR_lights_punctual")) for n in self.doc["nodes"]]
        return [(node, lights[held["light"]]) for node, held in named if held]

    def test_the_header_counts_the_whole_file(self) -> None:
        self.assertEqual(struct.unpack_from("<4sII", self.raw), (b"glTF", 2, len(self.raw)))
        self.assertEqual(len(self.bin), self.doc["buffers"][0]["byteLength"])

    def test_two_runs_write_the_same_bytes(self) -> None:
        self.assertEqual(self.raw, MARKET.build(small_scene()).pack())

    def test_every_triangle_faces_along_its_normals(self) -> None:
        for mesh in self.doc["meshes"]:
            for part in mesh["primitives"]:
                place, normal = (self.rows(part["attributes"][key]) for key in ("POSITION", "NORMAL"))
                corners = self.rows(part["indices"]).reshape(-1, 3)
                self.assertLess(corners.max(), len(place), mesh["name"])
                a, b, c = (place[corners[:, i]] for i in range(3))
                face = np.cross(b - a, c - a)
                self.assertGreater(np.linalg.norm(face, axis=1).min(), 1e-7, f"{mesh['name']} has an empty triangle")
                self.assertGreater((face * normal[corners[:, 0]]).sum(axis=1).min(), 0.0, mesh["name"])
                self.assertTrue(np.allclose(np.linalg.norm(normal, axis=1), 1.0, atol=1e-5), mesh["name"])

    def test_the_lights_are_more_than_a_tile_lists_and_no_more_than_a_renderer_holds(self) -> None:
        lamps = [light for _, light in self.lamps() if light["type"] != "directional"]
        self.assertGreater(len(lamps), LIGHTS_A_TILE)
        self.assertLessEqual(len(lamps), MAX_LIGHTS)
        self.assertTrue(all(light["range"] > 0.0 for light in lamps), "a light without a range reaches every tile")

    def test_no_lantern_holds_its_light_inside_its_paper(self) -> None:
        places = {node["name"]: np.array(node["translation"]) for node in self.doc["nodes"]}
        pairs = [name for name in places if name.startswith("Lantern_")]
        self.assertEqual(len(pairs), SCENE["lanterns"]["strings"] * SCENE["lanterns"]["each"])
        for name in pairs:
            below = places[name] - places[name.replace("Lantern_", "LanternLight_")]
            self.assertGreater(below[1], 0.23, name)

    def test_cameras_and_moon_look_where_the_scene_says(self) -> None:
        nodes = {node["name"]: node for node in self.doc["nodes"]}
        aims = {name: (eye, target) for name, (eye, target, _) in SCENE["cameras"].items()}
        aims["Moon"] = (SCENE["moon"]["from"], [0.0, 0.0, 0.0])
        for name, (eye, target) in aims.items():
            wanted = np.array(target, dtype=float) - np.array(eye, dtype=float)
            looks = turned(nodes[name]["rotation"], np.array([0.0, 0.0, -1.0]))
            self.assertGreater(looks @ wanted / math.hypot(*wanted), 0.99999, name)
            self.assertAlmostEqual(turned(nodes[name]["rotation"], np.array([1.0, 0.0, 0.0]))[1], 0.0, 5, name)
        self.assertIn(self.doc["scenes"][0]["extras"]["active_camera"], SCENE["cameras"])

    def test_stall_lights_shine_down(self) -> None:
        spots = [node for node, light in self.lamps() if light["type"] == "spot"]
        self.assertEqual(len(spots), 4 * SCENE["stalls"]["count"])
        for node in spots:
            self.assertLess(turned(node["rotation"], np.array([0.0, 0.0, -1.0]))[1], -0.999, node["name"])

    def test_the_cobbles_tile(self) -> None:
        for name, rows in MARKET.cobbles(256, 14, 7).items():
            inner = np.abs(np.diff(rows.astype(int), axis=1)).mean()
            seam = np.abs(rows[:, 0].astype(int) - rows[:, -1].astype(int)).mean()
            self.assertLess(seam, 2.0 * inner + 1.0, name)


if __name__ == "__main__":
    unittest.main()
