"""A binary glTF's meshes compressed by gltfpack (EXT_meshopt_compression), checked against its source.

Usage: gltfpack_glb.py <inputs dir> <asset dir> <out dir>

<inputs dir> holds what the asset's two locks name, as the hub's fetch-data-lock.py leaves them: source.lock's archive
extracted (with its stamp) and encoder.lock's meshoptimizer source tarball, whose gltfpack this script builds.
<asset dir> is assets/<name>, whose gltfpack.json fixes the options and everything else the bytes depend on. Images,
materials, samplers, cameras, lights and the scene's extras must survive; a difference fails the conversion. An asset
with a coplanar.json takes the scene separate_faces.py wrote into <inputs dir>, and fails when packing brings two faces
back onto one plane.
"""

import hashlib
import json
import math
import struct
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

STAMP = ".assetant-sha256"
GLB_MAGIC = 0x46546C67
JSON_CHUNK = 0x4E4F534A
BIN_CHUNK = 0x004E4942
IDENTITY = (1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0)
NORMALIZED = {5120: 127.0, 5121: 255.0, 5122: 32767.0, 5123: 65535.0}


def read_lock(path):
    """{file: sha256} from a hub data lock."""
    rows = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if fields and not fields[0].startswith("#"):
            rows[fields[1]] = fields[0]
    return rows


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_glb(path):
    """(JSON document, BIN chunk) of a GLB."""
    data = Path(path).read_bytes()
    magic, version, length = struct.unpack_from("<III", data, 0)
    if magic != GLB_MAGIC or version != 2 or length != len(data):
        raise ValueError(f"{path} is not a GLB 2.0 file")
    doc, binary, offset = None, b"", 12
    while offset < len(data):
        size, kind = struct.unpack_from("<II", data, offset)
        chunk = data[offset + 8:offset + 8 + size]
        if kind == JSON_CHUNK:
            doc = json.loads(chunk)
        elif kind == BIN_CHUNK:
            binary = chunk
        offset += 8 + size
    if doc is None:
        raise ValueError(f"{path} has no JSON chunk")
    return doc, binary


def write_glb(path, doc, binary):
    """A GLB of doc in compact JSON, padded with spaces, and binary padded with zeros, as gltfpack lays them out."""
    text = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    text += b" " * (-len(text) % 4)
    binary += b"\0" * (-len(binary) % 4)
    chunks = struct.pack("<II", len(text), JSON_CHUNK) + text
    if binary:
        chunks += struct.pack("<II", len(binary), BIN_CHUNK) + binary
    Path(path).write_bytes(struct.pack("<III", GLB_MAGIC, 2, 12 + len(chunks)) + chunks)


def mat_mul(a, b):
    return tuple(sum(a[k * 4 + row] * b[col * 4 + k] for k in range(4)) for col in range(4) for row in range(4))


def local_matrix(node):
    if "matrix" in node:
        return tuple(node["matrix"])
    tx, ty, tz = node.get("translation", (0.0, 0.0, 0.0))
    x, y, z, w = node.get("rotation", (0.0, 0.0, 0.0, 1.0))
    sx, sy, sz = node.get("scale", (1.0, 1.0, 1.0))
    return (sx * (1 - 2 * (y * y + z * z)), sx * 2 * (x * y + z * w), sx * 2 * (x * z - y * w), 0.0,
            sy * 2 * (x * y - z * w), sy * (1 - 2 * (x * x + z * z)), sy * 2 * (y * z + x * w), 0.0,
            sz * 2 * (x * z + y * w), sz * 2 * (y * z - x * w), sz * (1 - 2 * (x * x + y * y)), 0.0,
            tx, ty, tz, 1.0)


def transform(m, p, w=1.0):
    return tuple(m[row] * p[0] + m[4 + row] * p[1] + m[8 + row] * p[2] + m[12 + row] * w for row in range(3))


def scene_nodes(doc):
    """(node, world matrix) for every node the default scene draws, in the order a renderer walks them."""
    nodes = doc.get("nodes", [])
    scene = doc["scenes"][doc.get("scene", 0)]
    stack = [(index, IDENTITY) for index in reversed(scene.get("nodes", []))]
    while stack:
        index, parent = stack.pop()
        world = mat_mul(parent, local_matrix(nodes[index]))
        yield nodes[index], world
        stack.extend((child, world) for child in reversed(nodes[index].get("children", [])))


def position_corners(doc, accessor):
    """The eight corners of a POSITION accessor's box, dequantized as a normalized accessor reads."""
    acc = doc["accessors"][accessor]
    scale = NORMALIZED.get(acc["componentType"]) if acc.get("normalized") else None
    lo, hi = ([max(v / scale, -1.0) for v in acc[key]] if scale else acc[key] for key in ("min", "max"))
    return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


def image_hashes(doc, binary):
    views = doc.get("bufferViews", [])
    out = []
    for image in doc.get("images", []):
        view = views[image["bufferView"]]
        start = view.get("byteOffset", 0)
        out.append((image.get("mimeType"), hashlib.sha256(binary[start:start + view["byteLength"]]).hexdigest()))
    return sorted(out)


def round_all(values, digits):
    return [round(v, digits) for v in values]


def meshes_of(doc, world_nodes):
    """Triangles and attribute names per material name, over every instance, and the drawn world box."""
    triangles, attributes = {}, {}
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for node, world in world_nodes:
        for prim in doc["meshes"][node["mesh"]]["primitives"] if "mesh" in node else []:
            name = doc["materials"][prim["material"]].get("name", "") if "material" in prim else None
            count = doc["accessors"][prim.get("indices", prim["attributes"]["POSITION"])]["count"]
            triangles[name] = triangles.get(name, 0) + count // 3
            attributes.setdefault(name, set()).add(",".join(sorted(prim["attributes"])))
            for corner in position_corners(doc, prim["attributes"]["POSITION"]):
                point = transform(world, corner)
                lo = [min(a, b) for a, b in zip(lo, point, strict=True)]
                hi = [max(a, b) for a, b in zip(hi, point, strict=True)]
    return triangles, {k: sorted(v) for k, v in attributes.items()}, (lo, hi)


def lights_and_cameras(doc, world_nodes):
    """Cameras and punctual lights by their node's name: what they are, without their own names, and where."""
    lights = doc.get("extensions", {}).get("KHR_lights_punctual", {}).get("lights", [])
    cameras, punctual = {}, {}
    for node, world in world_nodes:
        pose = round_all(transform(world, (0, 0, 0)) + transform(world, (0, 0, -1), 0.0), 3)
        if "camera" in node:
            camera = {k: v for k, v in doc["cameras"][node["camera"]].items() if k != "name"}
            cameras[node.get("name", "")] = (json.dumps(camera, sort_keys=True), pose)
        light = node.get("extensions", {}).get("KHR_lights_punctual")
        if light is not None:
            fields = {k: v for k, v in lights[light["light"]].items() if k != "name"}
            punctual[node.get("name", "")] = (json.dumps(fields, sort_keys=True), pose)
    return cameras, punctual


def floats_alike(a, b):
    """Two JSON values equal up to float32 rounding, which gltfpack writes with nine digits."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(floats_alike(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(floats_alike(x, y) for x, y in zip(a, b, strict=True))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-9)
    return a == b


def keyed_alike(a, b):
    return a.keys() == b.keys() and all(
        floats_alike(json.loads(a[k][0]), json.loads(b[k][0])) and floats_alike(a[k][1], b[k][1]) for k in a)


def summary(doc, binary):
    world_nodes = list(scene_nodes(doc))
    triangles, attributes, box = meshes_of(doc, world_nodes)
    cameras, lights = lights_and_cameras(doc, world_nodes)
    return {"images": image_hashes(doc, binary), "samplers": doc.get("samplers", []),
            "materials": sorted(m.get("name", "") for m in doc.get("materials", [])),
            "triangles": triangles, "attributes": attributes, "box": box, "cameras": cameras, "lights": lights,
            "scene_extras": doc["scenes"][doc.get("scene", 0)].get("extras")}


def differences(source, packed, allowed_required):
    """What gltfpack's output lost or changed that the asset keeps; empty when nothing."""
    a, b = summary(*source), summary(*packed)
    found = [key for key in ("images", "samplers", "materials", "triangles", "attributes", "scene_extras")
             if a[key] != b[key]]
    found += [key for key in ("cameras", "lights") if not keyed_alike(a[key], b[key])]
    extent = max(h - lo for lo, h in zip(*a["box"], strict=True))
    if any(abs(x - y) > 1e-5 * extent for x, y in zip(a["box"][0] + a["box"][1], b["box"][0] + b["box"][1], strict=True)):
        found.append(f"box {a['box']} -> {b['box']}")
    extra = sorted(set(packed[0].get("extensionsRequired", [])) - set(allowed_required))
    if extra:
        found.append(f"extensionsRequired {extra}")
    return found


def build_gltfpack(inputs, asset_dir, config, work):
    """gltfpack built from encoder.lock's meshoptimizer tarball, after the tarball matched its pin."""
    tarball = f"meshoptimizer-{config['encoder']}.tar.gz"
    pinned = read_lock(asset_dir / "encoder.lock").get(tarball)
    if pinned is None or not (inputs / tarball).is_file() or sha256(inputs / tarball) != pinned:
        raise ValueError(f"{inputs / tarball} is missing or does not hash to encoder.lock's pin")
    with tarfile.open(inputs / tarball, "r:gz") as archive:
        archive.extractall(work, filter="data")
    source, build = work / tarball.removesuffix(".tar.gz"), work / "build"
    # No fused multiply-add, so every compiler and machine rounds the quantization alike.
    subprocess.run(["cmake", "-S", str(source), "-B", str(build), "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release",
                    "-DMESHOPT_BUILD_GLTFPACK=ON", f"-DCMAKE_CXX_COMPILER={config['cxx']}",
                    "-DCMAKE_CXX_FLAGS=-ffp-contract=off"], check=True, capture_output=True)
    subprocess.run(["cmake", "--build", str(build), "--target", "gltfpack"], check=True, capture_output=True)
    compiler = subprocess.run([config["cxx"], "--version"], check=True, capture_output=True, text=True).stdout
    return build / "gltfpack", {"encoder_tarball": tarball, "encoder_sha256": pinned,
                                "compiler": compiler.splitlines()[0]}


def pack(tool, config, source_glb, target, work):
    """gltfpack's GLB and its report; refuses a tool that is not the pinned version."""
    version = subprocess.run([str(tool), "-v"], check=False, capture_output=True, text=True).stdout.strip()
    if version != f"gltfpack {config['encoder']}":
        raise ValueError(f"{tool} reports {version!r}, not gltfpack {config['encoder']}")
    report = work / "gltfpack-report.json"
    run = subprocess.run([str(tool), "-i", str(source_glb), "-o", str(target), *config["options"], "-r", str(report)],
                         check=False, capture_output=True, text=True)
    # gltfpack warns when quantization moves positions or UVs too far: a warning here is a broken asset.
    if run.returncode != 0 or run.stdout.strip() or run.stderr.strip():
        raise RuntimeError(f"gltfpack {' '.join(config['options'])}: {run.returncode}\n{run.stdout}{run.stderr}")
    return version, json.loads(report.read_text(encoding="utf-8"))


def check_source(source, source_file, source_sha, asset_dir, glb):
    """Refuses an input that is neither the locked archive nor, for a scene taken apart, made from it."""
    if (asset_dir / "coplanar.json").is_file():
        made = source / "coplanar-report.json"
        report = json.loads(made.read_text(encoding="utf-8")) if made.is_file() else {}
        if report.get("source_sha256") != source_sha or report.get("scene_sha256") != sha256(source / glb):
            raise ValueError(f"{source / glb} was not made by separate_faces.py from source.lock's {source_file}")
        return
    stamp = (source / STAMP).read_text(encoding="utf-8").split()[0] if (source / STAMP).is_file() else None
    if stamp != source_sha:
        raise ValueError(f"{source} was not extracted from source.lock's {source_file} (stamp {stamp})")


def still_apart(tool, asset_dir, packed, work):
    """The packed scene's coplanar pairs, which must be none: packing rounds positions, so its own output is measured."""
    limits = json.loads((asset_dir / "coplanar.json").read_text(encoding="utf-8"))["packed"]
    plain = work / "plain.glb"
    subprocess.run([str(tool), "-i", str(packed), "-o", str(plain), "-noq"], check=True, capture_output=True)
    finder = Path(__file__).resolve().parent.parent / "coplanar" / "coplanar_faces.py"
    run = subprocess.run([sys.executable, "-I", str(finder), "--gap", str(limits["gap"]), "--area", str(limits["area"]),
                          "--width", str(limits["width"]), str(plain)], check=False, capture_output=True, text=True)
    if run.returncode != 0:
        raise ValueError(f"packing put faces onto one plane\n{run.stdout}{run.stderr}")
    return {"coplanar_pairs": 0}


def convert(inputs, asset_dir, out, build=build_gltfpack):
    config = json.loads((asset_dir / "gltfpack.json").read_text(encoding="utf-8"))
    name = asset_dir.name
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"{out} is not empty")
    (source_file, source_sha), = read_lock(asset_dir / "source.lock").items()
    source = inputs / source_file.removesuffix(".tar.xz")
    check_source(source, source_file, source_sha, asset_dir, config["glb"])
    source_glb = source / config["glb"]
    target = out / f"{name}.glb"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        tool, encoder = build(inputs, asset_dir, config, work)
        version, packed_report = pack(tool, config, source_glb, work / "packed.glb", work)
        doc, binary = read_glb(work / "packed.glb")
        apart = still_apart(tool, asset_dir, work / "packed.glb", work) if (asset_dir / "coplanar.json").is_file() else {}
    original = read_glb(source_glb)
    # gltfpack writes its own asset block: the credit and the exporter's name come back.
    doc["asset"]["generator"] = f"{original[0]['asset'].get('generator', 'unknown')}, {version}"
    doc["asset"]["copyright"] = config["copyright"]
    found = differences(original, (doc, binary), config["required"])
    if found:
        raise ValueError(f"gltfpack's output differs from {source_glb.name} in: {'; '.join(found)}")
    write_glb(target, doc, binary)
    for extra in config.get("copy", []):
        (out / extra).write_bytes((source / extra).read_bytes())
    report = {"source": source_file, "source_sha256": source_sha, "glb": config["glb"],
              "source_glb_bytes": source_glb.stat().st_size, "source_glb_sha256": sha256(source_glb),
              "encoder": version, **encoder, "config": config,
              "glb_bytes": target.stat().st_size, "glb_sha256": sha256(target), **apart,
              "gltfpack_report": packed_report}
    (out / "gltfpack-report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(f"{target.name}: {report['source_glb_bytes']} -> {report['glb_bytes']} B, {version}", flush=True)


def main(argv):
    if len(argv) != 4:
        sys.exit(__doc__)
    try:
        convert(Path(argv[1]), Path(argv[2]), Path(argv[3]))
    except ValueError as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main(sys.argv)
