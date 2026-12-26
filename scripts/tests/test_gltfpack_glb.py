"""The gltfpack converter's credit, checks and pins, with a stand-in for gltfpack."""

import hashlib
import importlib.util
import json
import pathlib
import struct
import sys
import tempfile
import unittest

TOOL = pathlib.Path(__file__).resolve().parents[1] / "meshopt" / "gltfpack_glb.py"
SPEC = importlib.util.spec_from_file_location("gltfpack_glb", TOOL)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load the converter")
PACK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PACK)

VERSION = "9.9"
# Rewrites the GLB as gltfpack does (its own asset block, required extensions), plus what MUTATION asks for.
FAKE_GLTFPACK = """import json, pathlib, sys
sys.path.insert(0, {tool_dir!r})
import gltfpack_glb as pack
args = sys.argv[1:]
if args == ["-v"]:
    print("gltfpack {version}")
    sys.exit(0)
if "-noq" in args:
    doc, binary = pack.read_glb(args[args.index("-i") + 1])
    if {mutation!r} == "flatten":
        doc["nodes"].append(dict(doc["nodes"][0]))
        doc["scenes"][0]["nodes"].append(len(doc["nodes"]) - 1)
    pack.write_glb(args[args.index("-o") + 1], doc, binary)
    sys.exit(0)
src, dst, report = args[args.index("-i") + 1], args[args.index("-o") + 1], args[args.index("-r") + 1]
doc, binary = pack.read_glb(src)
doc["asset"] = {{"version": "2.0", "generator": "gltfpack {version}"}}
doc["extensionsRequired"] = ["EXT_meshopt_compression"]
mutation = {mutation!r}
if mutation == "drop-extras":
    doc["scenes"][0].pop("extras")
if mutation == "move-camera":
    doc["nodes"][1]["translation"] = [0, 5, 9]
if mutation == "khr":
    doc["extensionsRequired"] = ["KHR_meshopt_compression"]
if mutation == "drop-normal":
    doc["meshes"][0]["primitives"][0]["attributes"].pop("NORMAL")
if mutation == "warn":
    print("Warning: position data has significant error (161%)")
pack.write_glb(dst, doc, binary)
pathlib.Path(report).write_text(json.dumps({{"options": args}}))
"""


def source_glb(path: pathlib.Path) -> None:
    image = b"\x89PNG not decoded"
    positions = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)
    normals = struct.pack("<9f", 0, 0, 1, 0, 0, 1, 0, 0, 1)
    binary = positions + normals + image
    doc = {
        "asset": {"version": "2.0", "generator": "exporter", "copyright": "Thing by someone, CC BY 4.0"},
        "extensionsUsed": ["KHR_lights_punctual"],
        "extensions": {"KHR_lights_punctual": {"lights": [{"name": "Sun", "type": "directional", "intensity": 3}]}},
        "scene": 0,
        "scenes": [{"nodes": [0, 1, 2], "extras": {"active_camera": "Cam"}}],
        "nodes": [{"mesh": 0, "name": "Card", "translation": [2, 0, 0]},
                  {"camera": 0, "name": "Cam", "translation": [0, 1, 4]},
                  {"name": "Light", "extensions": {"KHR_lights_punctual": {"light": 0}}}],
        "cameras": [{"name": "Cam", "type": "perspective", "perspective": {"yfov": 0.7, "znear": 0.1}}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1}, "material": 0}]}],
        "materials": [{"name": "Paint", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}],
        "textures": [{"source": 0, "sampler": 0}],
        "samplers": [{"magFilter": 9729}],
        "images": [{"mimeType": "image/png", "bufferView": 2}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3", "min": [0, 0, 0],
                       "max": [1, 1, 0]},
                      {"bufferView": 1, "componentType": 5126, "count": 3, "type": "VEC3"}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": 36}, {"buffer": 0, "byteOffset": 36, "byteLength": 36},
                        {"buffer": 0, "byteOffset": 72, "byteLength": len(image)}],
        "buffers": [{"byteLength": len(binary)}],
    }
    PACK.write_glb(path, doc, binary)


class ConverterTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)
        self.inputs = self.root / "in"
        self.asset = self.root / "assets" / "Thing"
        self.asset.mkdir(parents=True)
        source = self.inputs / "Thing"
        source.mkdir(parents=True)
        source_glb(source / "Thing.glb")
        (source / "report.json").write_text("{}\n")
        sha = hashlib.sha256(b"the source archive").hexdigest()
        (self.asset / "source.lock").write_text(f"{sha} Thing.tar.xz https://example.invalid/Thing.tar.xz\n")
        (source / PACK.STAMP).write_text(f"{sha} 4\n")
        tarball = self.inputs / f"meshoptimizer-{VERSION}.tar.gz"
        tarball.write_bytes(b"the encoder's source")
        (self.asset / "encoder.lock").write_text(
            f"{hashlib.sha256(tarball.read_bytes()).hexdigest()} {tarball.name} https://example.invalid/{tarball.name}\n")
        self.config = {"glb": "Thing.glb", "encoder": VERSION, "cxx": "c++", "options": ["-kv", "-cc"],
                       "required": ["EXT_meshopt_compression", "KHR_mesh_quantization"], "copy": ["report.json"],
                       "copyright": "Thing by someone, CC BY 4.0; compressed"}
        (self.asset / "gltfpack.json").write_text(json.dumps(self.config))
        self.out = self.root / "out"
        self.mutation = None

    def fake_build(self, _inputs, _asset, _config, work):
        tool = work / "gltfpack"
        script = FAKE_GLTFPACK.format(tool_dir=str(TOOL.parent), version=VERSION, mutation=self.mutation)
        tool.write_text(f"#!{sys.executable}\n{script}")
        tool.chmod(0o755)
        return tool, {"encoder_tarball": "stand-in"}

    def convert(self) -> tuple[dict, dict]:
        PACK.convert(self.inputs, self.asset, self.out, build=self.fake_build)
        doc, _ = PACK.read_glb(self.out / "Thing.glb")
        return doc, json.loads((self.out / "gltfpack-report.json").read_text())

    def test_the_credit_and_the_exporter_come_back_and_the_report_records_the_run(self) -> None:
        doc, report = self.convert()
        self.assertEqual(doc["asset"]["copyright"], "Thing by someone, CC BY 4.0; compressed")
        self.assertEqual(doc["asset"]["generator"], f"exporter, gltfpack {VERSION}")
        self.assertEqual(report["gltfpack_report"]["options"][-2], "-r")
        self.assertEqual(report["gltfpack_report"]["options"][4:6], ["-kv", "-cc"])
        self.assertEqual(report["glb_sha256"], hashlib.sha256((self.out / "Thing.glb").read_bytes()).hexdigest())
        self.assertEqual(report["encoder"], f"gltfpack {VERSION}")
        files = sorted(p.name for p in self.out.iterdir())
        self.assertEqual(files, ["Thing.glb", "gltfpack-report.json", "report.json"])

    def test_a_lost_extra_camera_attribute_or_an_unread_extension_is_refused(self) -> None:
        for mutation, what in (("drop-extras", "scene_extras"), ("move-camera", "cameras"),
                               ("drop-normal", "attributes"), ("khr", "KHR_meshopt_compression")):
            with self.subTest(mutation=mutation):
                self.mutation = mutation
                with self.assertRaisesRegex(ValueError, what):
                    self.convert()
                self.assertFalse((self.out / "Thing.glb").exists())

    def test_a_gltfpack_warning_fails_the_conversion(self) -> None:
        self.mutation = "warn"
        with self.assertRaisesRegex(RuntimeError, "significant error"):
            self.convert()

    def take_apart(self) -> pathlib.Path:
        """The asset with a coplanar.json, and the report separate_faces.py leaves beside the scene it made."""
        (self.asset / "coplanar.json").write_text(json.dumps({"scene": "Thing.glb", "packed": {"gap": 0.001, "area": 1e-4, "width": 0.001}}))
        source = self.inputs / "Thing"
        pin = (source / PACK.STAMP).read_text().split()[0]
        (source / PACK.STAMP).unlink()
        made = source / "coplanar-report.json"
        made.write_text(json.dumps({"source_sha256": pin, "scene_sha256": PACK.sha256(source / "Thing.glb")}))
        return made

    def test_a_scene_taken_apart_is_packed_and_its_output_measured(self) -> None:
        self.take_apart()
        _, report = self.convert()
        self.assertEqual(report["coplanar_pairs"], 0)

    def test_packing_that_brings_two_faces_together_is_refused(self) -> None:
        self.take_apart()
        self.mutation = "flatten"
        with self.assertRaisesRegex(ValueError, "onto one plane"):
            self.convert()

    def test_a_scene_that_changed_after_it_was_taken_apart_is_refused(self) -> None:
        made = self.take_apart()
        made.write_text(json.dumps(json.loads(made.read_text()) | {"scene_sha256": "0" * 64}))
        with self.assertRaisesRegex(ValueError, "was not made by separate_faces.py"):
            self.convert()

    def test_a_source_or_encoder_off_its_pin_is_refused(self) -> None:
        stamp = self.inputs / "Thing" / PACK.STAMP
        good = stamp.read_text()
        stamp.write_text("0" * 64 + " 4\n")
        with self.assertRaisesRegex(ValueError, "was not extracted from"):
            self.convert()
        stamp.write_text(good)
        lock = self.asset / "encoder.lock"
        lock.write_text("0" * 64 + lock.read_text()[64:])
        with self.assertRaisesRegex(ValueError, "does not hash to encoder.lock"):
            PACK.convert(self.inputs, self.asset, self.out)


if __name__ == "__main__":
    unittest.main()
