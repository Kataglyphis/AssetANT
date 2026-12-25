#!/usr/bin/env python3
"""Writes LanternMarket.glb, a small night market under strings of lanterns: many short-ranged lights, few for each place.

    python3 -I scripts/lanterns/lantern_market.py assets/LanternMarket/scene.json <out dir>

Everything the bytes depend on is in scene.json and here. Lengths are metres, y is up, and the lane runs along x.
"""

import io
import json
import math
import pathlib
import random
import struct
import sys
from typing import Any

import numpy as np
from PIL import Image

FLOAT, UINT = 5126, 5125
Vec = tuple[float, float, float]


class Mesh:
    """Triangles of one material, with normals and UVs."""

    def __init__(self) -> None:
        self.rows: list[tuple[float, ...]] = []
        self.indices: list[int] = []

    def quad(self, corners: list[Vec], size: tuple[float, float] = (1.0, 1.0)) -> None:
        """Four corners, counter-clockwise from the front; `size` is how often the texture repeats."""
        a, b, d = (np.array(corners[i]) for i in (0, 1, 3))
        normal = np.cross(b - a, d - a)
        normal = normal / np.linalg.norm(normal)
        first = len(self.rows)
        for corner, (u, v) in zip(corners, ((0, 1), (1, 1), (1, 0), (0, 0)), strict=True):
            self.rows.append((*corner, *normal, u * size[0], v * size[1]))
        self.indices += [first + i for i in (0, 1, 2, 0, 2, 3)]

    def box(self, low: Vec, high: Vec) -> None:
        (x0, y0, z0), (x1, y1, z1) = low, high
        wide, tall, deep = x1 - x0, y1 - y0, z1 - z0
        self.quad([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (wide, tall))
        self.quad([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], (wide, tall))
        self.quad([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], (deep, tall))
        self.quad([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (deep, tall))
        self.quad([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], (wide, deep))
        self.quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (wide, deep))

    def ball(self, centre: Vec, radius: Vec, around: int, up: int) -> None:
        first = len(self.rows)
        for ring in range(up + 1):
            tilt = math.pi * ring / up
            for step in range(around + 1):
                turn = 2.0 * math.pi * step / around
                out = (math.sin(tilt) * math.cos(turn), math.cos(tilt), math.sin(tilt) * math.sin(turn))
                place = [c + r * o for c, r, o in zip(centre, radius, out, strict=True)]
                bent = np.array([o / r for o, r in zip(out, radius, strict=True)])
                bent = bent / np.linalg.norm(bent)
                self.rows.append((*place, *bent, step / around, ring / up))
        for ring in range(up):
            for step in range(around):
                a = first + ring * (around + 1) + step
                below = a + around + 1
                self.indices += [a, a + 1, below + 1] if ring > 0 else []
                self.indices += [a, below + 1, below] if ring < up - 1 else []


class Glb:
    """A glTF document and its one buffer."""

    def __init__(self, title: str) -> None:
        self.bin = bytearray()
        self.doc: dict[str, Any] = {
            "asset": {"version": "2.0", "generator": "AssetANT lantern_market.py", "copyright": title},
            "extensionsUsed": ["KHR_lights_punctual", "KHR_materials_emissive_strength"],
            "extensions": {"KHR_lights_punctual": {"lights": []}},
            "scene": 0,
            "scenes": [{"name": "LanternMarket", "nodes": [], "extras": {"active_camera": "Overview"}}],
            "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}],
        }
        self.materials: dict[str, int] = {}

    def add(self, kind: str, row: dict[str, Any]) -> int:
        rows = self.doc.setdefault(kind, [])
        rows.append(row)
        return len(rows) - 1

    def view(self, data: bytes, target: int | None = None) -> int:
        self.bin += b"\0" * (-len(self.bin) % 4)
        row = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(data)}
        self.bin += data
        return self.add("bufferViews", row | ({"target": target} if target else {}))

    def texture(self, pixels: np.ndarray, name: str) -> dict[str, int]:
        png = io.BytesIO()
        Image.fromarray(pixels).save(png, "PNG", compress_level=9)
        image = {"name": name, "mimeType": "image/png", "bufferView": self.view(png.getvalue())}
        return {"index": self.add("textures", {"sampler": 0, "source": self.add("images", image)})}

    def mesh(self, name: str, parts: dict[str, Mesh]) -> int:
        primitives = []
        for material, part in parts.items():
            rows = np.array(part.rows, dtype="<f4")
            attributes = {}
            for key, columns in (("POSITION", slice(0, 3)), ("NORMAL", slice(3, 6)), ("TEXCOORD_0", slice(6, 8))):
                column = rows[:, columns]
                row = {"bufferView": self.view(column.tobytes(), 34962), "componentType": FLOAT, "count": len(rows)}
                row["type"] = f"VEC{column.shape[1]}"
                if key == "POSITION":
                    row |= {"min": column.min(axis=0).tolist(), "max": column.max(axis=0).tolist()}
                attributes[key] = self.add("accessors", row)
            data = np.array(part.indices, dtype="<u4").tobytes()
            row = {"bufferView": self.view(data, 34963), "componentType": UINT, "count": len(part.indices)}
            indices = self.add("accessors", row | {"type": "SCALAR"})
            primitives.append({"attributes": attributes, "indices": indices, "material": self.materials[material]})
        return self.add("meshes", {"name": name, "primitives": primitives})

    def light(self, row: dict[str, Any]) -> int:
        lights = self.doc["extensions"]["KHR_lights_punctual"]["lights"]
        lights.append(row)
        return len(lights) - 1

    def node(self, name: str, place: Vec, **more: Any) -> None:
        row = {"name": name, "translation": [round(c, 4) for c in place]} | more
        self.doc["scenes"][0]["nodes"].append(self.add("nodes", row))

    def lamp(self, name: str, place: Vec, light: int, **more: Any) -> None:
        self.node(name, place, extensions={"KHR_lights_punctual": {"light": light}}, **more)

    def pack(self) -> bytes:
        self.bin += b"\0" * (-len(self.bin) % 4)
        self.doc["buffers"] = [{"byteLength": len(self.bin)}]
        text = json.dumps(self.doc, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        size = 12 + 8 + len(text) + 8 + len(self.bin)
        head = struct.pack("<4sIIII", b"glTF", 2, size, len(text), 0x4E4F534A)
        return head + text + struct.pack("<II", len(self.bin), 0x004E4942) + bytes(self.bin)


def cobbles(size: int, across: int, seed: int) -> dict[str, np.ndarray]:
    """Rounded stones in wet joints that tile: colour, a tangent-space normal, and roughness in green."""
    dice = np.random.Generator(np.random.PCG64(seed))
    at = (np.arange(size) + 0.5) * across / size
    x, y = np.meshgrid(at, at)
    shift, tint = dice.uniform(-0.22, 0.22, (across, across, 2)), dice.uniform(0.75, 1.25, (across, across))
    nearest, second = np.full((size, size), 9.0), np.full((size, size), 9.0)
    stone = np.zeros((size, size))
    for step_y in (-1, 0, 1):
        for step_x in (-1, 0, 1):
            row, column = np.floor(y).astype(int) + step_y, np.floor(x).astype(int) + step_x
            own = shift[row % across, column % across]
            # Every second row stands half a stone aside, so `across` must be even.
            aside = 0.25 * np.where(row % 2 == 0, 1.0, -1.0)
            away = np.hypot(x - column - 0.5 - own[..., 0] - aside, y - row - 0.5 - own[..., 1])
            closer = away < nearest
            second = np.where(closer, nearest, np.minimum(second, away))
            stone = np.where(closer, tint[row % across, column % across], stone)
            nearest = np.where(closer, away, nearest)
    height = np.sqrt(np.clip((second - nearest) / 0.45, 0.0, 1.0))
    slope_x = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * size / across / 2.0 * 0.12
    slope_y = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * size / across / 2.0 * 0.12
    normal = np.stack([-slope_x, slope_y, np.ones_like(height)], axis=2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    colour = np.array([0.52, 0.50, 0.53]) * (stone * (0.35 + 0.65 * height))[..., None]
    rough = 0.12 + 0.5 * height * np.clip(stone, 0.8, 1.2)
    surface = np.stack([np.ones_like(rough), rough, np.zeros_like(rough)], axis=2)
    to_bytes = [("colour", colour), ("normal", normal * 0.5 + 0.5), ("surface", surface)]
    return {name: np.clip(rows * 255.0 + 0.5, 0, 255).astype(np.uint8) for name, rows in to_bytes}


def stripes(size: int, first: list[float], second: list[float]) -> np.ndarray:
    """An awning's cloth: four pairs of stripes across the texture."""
    pick = (np.arange(size) * 8 // size) % 2 == 0
    row = np.where(pick[:, None], np.array(first), np.array(second))
    return np.broadcast_to((row * 255.0 + 0.5).astype(np.uint8), (size, size, 3)).copy()


def add_materials(glb: Glb, scene: dict[str, Any]) -> None:
    def add(name: str, colour: list[float], roughness: float, **more: Any) -> None:
        pbr = {"baseColorFactor": [*colour, 1.0], "metallicFactor": 0.0, "roughnessFactor": roughness}
        pbr |= more.pop("pbr", {})
        glb.materials[name] = glb.add("materials", {"name": name, "pbrMetallicRoughness": pbr} | more)

    stone = {name: glb.texture(rows, f"cobbles_{name}") for name, rows in cobbles(**scene["cobbles"]).items()}
    ground = {"baseColorTexture": stone["colour"], "metallicRoughnessTexture": stone["surface"], "metallicFactor": 1.0}
    add("ground", [1.0, 1.0, 1.0], 1.0, pbr=ground, normalTexture=stone["normal"])
    for name, (colour, roughness) in scene["plain"].items():
        add(name, colour, roughness)
    for index, (first, second) in enumerate(scene["cloths"]):
        cloth = glb.texture(stripes(256, first, second), f"cloth_{index}")
        add(f"cloth_{index}", [1.0, 1.0, 1.0], 0.85, pbr={"baseColorTexture": cloth}, doubleSided=True)
    for name, colour in (scene["lanterns"]["colours"] | scene["glows"]).items():
        strength = {"KHR_materials_emissive_strength": {"emissiveStrength": scene["emissive_strength"]}}
        add(f"glow_{name}", colour, 0.9, emissiveFactor=colour, extensions=strength)


def add_windows(panes: Mesh, front: int, dice: random.Random) -> None:
    """Some lit windows on two floors of the wall that faces `front` along z."""
    for floor in range(2):
        low, high = 1.4 + 2.4 * floor, 2.6 + 2.4 * floor
        for column in (-1.4, 0.0, 1.4):
            if dice.random() < 0.55:
                left, right, z = column - 0.4 * front, column + 0.4 * front, 2.02 * front
                panes.quad([(left, low, z), (right, low, z), (right, high, z), (left, high, z)])


def add_ground_and_houses(glb: Glb, scene: dict[str, Any], dice: random.Random) -> None:
    long, deep = scene["plaza"]
    plaza = Mesh()
    corners = [(-long / 2, 0.0, deep / 2), (long / 2, 0.0, deep / 2), (long / 2, 0.0, -deep / 2)]
    plaza.quad([*corners, (-long / 2, 0.0, -deep / 2)], (long / scene["tile"], deep / scene["tile"]))
    glb.node("Plaza", (0.0, 0.0, 0.0), mesh=glb.mesh("Plaza", {"ground": plaza}))
    houses = scene["houses"]
    for side in (-1, 1):
        for index in range(houses["count"]):
            wide, tall = houses["width"], houses["height"] + dice.uniform(-1.0, 1.5)
            wall, roof, panes = Mesh(), Mesh(), Mesh()
            wall.box((-wide / 2, 0.0, -2.0), (wide / 2, tall, 2.0))
            roof.box((-wide / 2 - 0.2, tall, -2.3), (wide / 2 + 0.2, tall + 0.35, 2.3))
            add_windows(panes, 1 if side < 0 else -1, dice)
            parts = {f"plaster_{index % 3}": wall, "tiles": roof} | ({"glow_window": panes} if panes.rows else {})
            place = ((index - (houses["count"] - 1) / 2) * wide, 0.0, side * houses["away"])
            name = f"House_{'S' if side > 0 else 'N'}{index}"
            glb.node(name, place, mesh=glb.mesh(name, parts))


def stall_mesh(glb: Glb, cloth: int, goods: str) -> int:
    """A counter with its goods under a striped awning; it faces +z."""
    wood, awning, ware = Mesh(), Mesh(), Mesh()
    wood.box((-1.6, 0.0, -0.2), (1.6, 0.9, 0.6))
    wood.box((-1.7, 0.9, -0.3), (1.7, 0.98, 0.7))
    for x in (-1.65, 1.55):
        wood.box((x, 0.0, -1.3), (x + 0.1, 2.75, -1.2))
        wood.box((x, 0.0, 0.8), (x + 0.1, 2.35, 0.9))
    awning.quad([(-1.9, 2.3, 1.3), (1.9, 2.3, 1.3), (1.9, 2.85, -1.4), (-1.9, 2.85, -1.4)])
    awning.quad([(-1.9, 2.05, 1.3), (1.9, 2.05, 1.3), (1.9, 2.3, 1.3), (-1.9, 2.3, 1.3)], (1.0, 0.1))
    for level, count in enumerate((5, 4, 3)):
        for heap in (-1.0, 0.0, 1.0):
            for index in range(count):
                x = heap + (index - (count - 1) / 2) * 0.17
                ware.ball((x, 1.06 + 0.14 * level, 0.35 - 0.09 * level), (0.085, 0.085, 0.085), 12, 8)
    return glb.mesh(f"Stall_{cloth}_{goods}", {"wood": wood, f"cloth_{cloth}": awning, goods: ware})


def add_stalls(glb: Glb, scene: dict[str, Any]) -> None:
    stalls, spot = scene["stalls"], scene["stall_light"]
    meshes = [stall_mesh(glb, i, stalls["goods"][i % len(stalls["goods"])]) for i in range(len(scene["cloths"]))]
    cone = {"innerConeAngle": spot["inner"], "outerConeAngle": spot["outer"]}
    light = glb.light({"name": "Stall", "type": "spot", "spot": cone} | spot["light"])
    down = [-math.sqrt(0.5), 0.0, 0.0, math.sqrt(0.5)]
    for side in (-1, 1):
        for index in range(stalls["count"]):
            x, z = (index - (stalls["count"] - 1) / 2) * stalls["apart"], side * stalls["away"]
            name = f"{'S' if side > 0 else 'N'}{index}"
            turn = {"rotation": [0.0, 1.0, 0.0, 0.0]} if side > 0 else {}
            glb.node(f"Stall_{name}", (x, 0.0, z), mesh=meshes[(index + (side > 0) * 2) % len(meshes)], **turn)
            for lamp in (-0.8, 0.8):
                glb.lamp(f"StallLight_{name}_{'R' if lamp > 0 else 'L'}", (x + lamp, 2.2, z - side * 0.35), light, rotation=down)


def add_lanterns(glb: Glb, scene: dict[str, Any], dice: random.Random) -> None:
    lanterns = scene["lanterns"]
    colours = list(lanterns["colours"])
    meshes, lights = {}, {}
    for name in colours:
        paper, caps = Mesh(), Mesh()
        paper.ball((0.0, 0.0, 0.0), (0.17, 0.2, 0.17), 16, 10)
        caps.box((-0.06, 0.18, -0.06), (0.06, 0.23, 0.06))
        caps.box((-0.06, -0.23, -0.06), (0.06, -0.18, 0.06))
        meshes[name] = glb.mesh(f"Lantern_{name}", {f"glow_{name}": paper, "wood": caps})
        lights[name] = glb.light({"name": name, "type": "point", "color": lanterns["colours"][name]} | lanterns["light"])
    half = lanterns["span"] / 2
    for string in range(lanterns["strings"]):
        x = (string - (lanterns["strings"] - 1) / 2) * lanterns["apart"]
        rope, last = Mesh(), None
        for index in range(lanterns["each"]):
            across = (index + 0.5) / lanterns["each"] * 2.0 - 1.0
            y = lanterns["height"] - lanterns["sag"] * (1.0 - across * across)
            here = (x + dice.uniform(-0.1, 0.1), y, across * half)
            name = colours[(string + index) % len(colours)]
            glb.node(f"Lantern_{string}_{index}", here, mesh=meshes[name])
            # Below the paper, which would keep the light in where a renderer traces its shadows.
            glb.lamp(f"LanternLight_{string}_{index}", (here[0], y - 0.3, here[2]), lights[name])
            top = (here[0], y + 0.24, here[2])
            if last is not None:
                rope.quad([last, top, (top[0], top[1] + 0.03, top[2]), (last[0], last[1] + 0.03, last[2])])
            last = top
        glb.node(f"Rope_{string}", (0.0, 0.0, 0.0), mesh=glb.mesh(f"Rope_{string}", {"rope": rope}))


def add_braziers(glb: Glb, scene: dict[str, Any]) -> None:
    iron, coals = Mesh(), Mesh()
    iron.box((-0.3, 0.0, -0.3), (0.3, 0.75, 0.3))
    coals.ball((0.0, 0.78, 0.0), (0.26, 0.12, 0.26), 16, 8)
    mesh = glb.mesh("Brazier", {"iron": iron, "glow_coals": coals})
    light = glb.light({"name": "Brazier", "type": "point"} | scene["braziers"]["light"])
    for index, (x, z) in enumerate(scene["braziers"]["places"]):
        glb.node(f"Brazier_{index}", (x, 0.0, z), mesh=mesh)
        glb.lamp(f"BrazierLight_{index}", (x, 1.3, z), light)


def facing(eye: list[float], target: list[float]) -> list[float]:
    """The rotation that turns a camera's or a light's -z from `eye` to `target`, without roll."""
    away = np.array(eye, dtype=float) - np.array(target, dtype=float)
    yaw = math.atan2(away[0], away[2])
    pitch = -math.atan2(away[1], math.hypot(away[0], away[2]))
    (sy, cy), (sp, cp) = ((math.sin(a / 2), math.cos(a / 2)) for a in (yaw, pitch))
    return [round(c, 6) for c in (cy * sp, sy * cp, -sy * sp, cy * cp)]


def add_cameras_and_moon(glb: Glb, scene: dict[str, Any]) -> None:
    for name, (eye, target, degrees) in scene["cameras"].items():
        lens = {"yfov": round(math.radians(degrees), 6), "znear": 0.1, "zfar": 200.0}
        camera = glb.add("cameras", {"name": name, "type": "perspective", "perspective": lens})
        glb.node(name, tuple(eye), camera=camera, rotation=facing(eye, target))
    moon = glb.light({"name": "Moon", "type": "directional"} | scene["moon"]["light"])
    glb.lamp("Moon", tuple(scene["moon"]["from"]), moon, rotation=facing(scene["moon"]["from"], [0.0, 0.0, 0.0]))


def build(scene: dict[str, Any]) -> Glb:
    glb, dice = Glb(scene["credit"]), random.Random(scene["seed"])
    add_materials(glb, scene)
    add_ground_and_houses(glb, scene, dice)
    add_stalls(glb, scene)
    add_lanterns(glb, scene, dice)
    add_braziers(glb, scene)
    add_cameras_and_moon(glb, scene)
    return glb


def main(arguments: list[str]) -> int:
    if len(arguments) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    glb = build(json.loads(pathlib.Path(arguments[0]).read_text(encoding="utf-8")))
    out = pathlib.Path(arguments[1])
    out.mkdir(parents=True, exist_ok=True)
    (out / "LanternMarket.glb").write_bytes(glb.pack())
    nodes = glb.doc["nodes"]
    print(f"{len(nodes)} nodes, {sum('KHR_lights_punctual' in n.get('extensions', {}) for n in nodes)} lights")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
