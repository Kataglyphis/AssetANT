# Converter guides

These guides own the independent scene, image and mesh converters. Asset metadata, archives and release
rules stay in [Assets](assets.md). Release-only assets follow the complete
[shared publication ordering](assets.md#release-only-publication).

## Layout

| Path | What |
| --- | --- |
| `assets/<name>/export-gltf.json` | Optional: the glTF export's settings |
| `scripts/blender/export_gltf.py` | Runs inside Blender: bakes a scene's box-projected and procedural materials into tiling textures and exports glTF 2.0 ([below](#converting-a-blender-scene-to-gltf)) |
| `assets/<name>/cubemap.json` | Optional: the HDRI's URL and SHA-256, and the cube-face settings |
| `scripts/cubemap/equirect_to_cubemap.py` | Six sRGB PNG cube faces from an equirectangular Radiance HDR ([below](#converting-an-hdri-to-cube-faces)) |
| `assets/<name>/ktx2.json`, `source.lock`, `encoder.lock` | Optional: the KTX2 conversion's settings, and the hub data locks of its source and encoder |
| `scripts/ktx2/gltf_to_ktx2.py` | A glTF's images as UASTC KTX2 with mip chains and Zstandard, named by `KHR_texture_basisu` alone ([below](#converting-gltf-textures-to-ktx2)) |
| `assets/<name>/gltfpack.json`, `source.lock`, `encoder.lock` | Optional: the gltfpack options, and the hub data locks of its source GLB and meshoptimizer |
| `scripts/meshopt/gltfpack_glb.py` | A binary glTF's meshes compressed by gltfpack (`EXT_meshopt_compression`), checked against its source ([below](#compressing-a-glbs-meshes-with-gltfpack)) |
| `assets/<name>/scene.json` | Optional: what a generated scene consists of |
| `scripts/lanterns/lantern_market.py` | Writes the `LanternMarket` scene from its `scene.json` ([below](#generating-the-lantern-market)) |

## Converting a Blender scene to glTF

`scripts/blender/export_gltf.py` turns a Blender scene into glTF 2.0 that real-time renderers can load. It runs
inside the Blender that saved the scene (5.3.0 for `Colosseum.blend`), headless and without auto-run scripts:

```bash
blender -b -Y Colosseum/Colosseum.blend --python scripts/blender/export_gltf.py -- \
  --out Resources/Models/Colosseum-gltf --config assets/Colosseum-gltf/export-gltf.json --name Colosseum-gltf
```

It never saves the `.blend`. What it changes, and why:

- Image textures placed by Box projection, and procedural brick materials, become tiling textures that Cycles
  bakes (base colour, roughness, metallic and a tangent-space normal map from the bump relief), on UVs generated
  from the same projection. A map without variation becomes a factor. `bake_inputs` overrides node-group inputs
  for the bake: the Colosseum turns its wall dirt off, which would repeat with every tile.
- Materials made only of 3D noise get their mean colour.
- A per-face colour attribute becomes a palette of materials (`palette`), so faces split no vertices.
- N-gons are triangulated in the mesh data, so linked duplicates still share one mesh and every mesh gets
  tangents.
- `decimate`, `decimate_large` and `render_visibility` make lighter variants: `Colosseum-web` swaps in the
  scene's own low-detail crowd and leaves out the arena net. Collapse decimation cannot shrink a crowd built
  from thousands of small boxes; it breaks it apart.
- `export-report.json` beside the export records the Blender version, the source's SHA-256 and each material's
  treatment.

The bake runs on the CPU when Cycles finds no GPU. The output is not byte-reproducible across Blender builds, so a converted asset is release-only (`source` is `null`). Pack it
from `Resources/Models/<name>` with `pack.sh --record`. The `NOTICE.txt` in its `licenses` folder names
the changes, which CC BY 4.0 requires.

## Converting an HDRI to cube faces

`scripts/cubemap/equirect_to_cubemap.py` turns an equirectangular Radiance HDR into six sRGB PNG faces in
Vulkan's cubemap convention (+X, -X, +Y, -Y, +Z, -Z, each face's row 0 at its top), the layout
BeschleunigerBallett's skybox loads. Everything the bytes depend on is in `assets/<name>/cubemap.json`: the HDRI's
URL and SHA-256 (a file that hashes otherwise is refused), the face size, the supersampling, an exposure applied
before clipping to 1 and sRGB encoding, a yaw about +Y, and the face file names. `--stats` prints the HDRI's size,
its peak and where it is, which places the sun for the yaw.

```bash
curl -fLo .work/sky.hdr "$(jq -r .hdri.url assets/<name>/cubemap.json)"
python3 -I scripts/cubemap/equirect_to_cubemap.py .work/sky.hdr .work/Resources/Models/<name> assets/<name>/cubemap.json
bash scripts/pack.sh --record .work/Resources dist <name>
```

The faces hash the same in the family image and on hosts with other builds. The HDRI sits in no repository, so
the asset is still release-only (`source` is `null`).
`scripts/tests/test_equirect_to_cubemap.py` checks the orientation, the yaw, the seams and the pin on a synthetic HDR.

## Converting glTF textures to KTX2

`scripts/ktx2/gltf_to_ktx2.py` re-encodes a glTF's images for GPUs that sample block-compressed textures: UASTC 4x4
blocks, which a loader transcodes to BC7, ETC2 or ASTC without decoding them, a full mip chain, and Zstandard on each
level. Every texture names its KTX2 through `KHR_texture_basisu` alone, which the glTF requires; no PNG or JPEG copy
stays. Two hub data locks beside `ktx2.json` pin the inputs: `source.lock` the published glTF archive, `encoder.lock`
KTX-Software's builds for arm64 and x86_64, whose `ktx create` encodes and `ktx validate --gltf-basisu` checks each
file. The converter checks both hashes again; `ktx2.json` fixes the rest.

```bash
fetch=third_party/ANTfrastructure/linux/scripts/lib/fetch-data-lock.py
python3 -I "$fetch" --lock assets/Colosseum-ktx2/source.lock --dest .work/in --extract
python3 -I "$fetch" --lock assets/Colosseum-ktx2/encoder.lock --dest .work/in
python3 -I scripts/ktx2/gltf_to_ktx2.py .work/in assets/Colosseum-ktx2 .work/Resources/Models/Colosseum-ktx2
bash scripts/pack.sh --record .work/Resources dist Colosseum-ktx2
```

- Base colour, emissive, sheen and specular colour maps are sRGB with BT.709 primaries, every other slot linear
  without primaries, as `KHR_texture_basisu` requires. An image sampled both ways is refused.
- UASTC quality 2 without rate-distortion optimisation, for quality first. Higher levels gained under 2 dB of PSNR
  at about 50 times the encode time. RDO saved bytes but cost 4 to 8 dB.
- Each mip level is the 2x2 box average, sRGB maps averaged in linear light, that both BeschleunigerBallett renderers
  compute for a PNG or JPEG themselves, so a texture differs from its source by UASTC's error alone.
- `--threads` is fixed in `ktx2.json`: the blocks do not depend on it, but `ktx create` records it in each file.
  `--no-sse` keeps x86_64 off the SSE path, which arm64 has no counterpart of.
- The buffer is copied byte for byte under the asset's name; meshes, materials, samplers, nodes and lights are
  unchanged, and the JSON keeps the source's compact layout.
- `ktx2-report.json` records the source and encoder hashes, the settings, and each texture's hashes, colour space and
  the base-level PSNR `ktx create` measured against its source.

Clean runs in the family image give the same files and archive, on arm64 and on x86_64. Its input is release-only,
so the asset is too (`source` is `null`). `scripts/tests/test_gltf_to_ktx2.py` checks the rewrite, the colour spaces and both pins with a stand-in for `ktx`.

## Generating the lantern market

`LanternMarket` shows and times lighting with many small lights: 160 lanterns, 28 spots under the awnings, four
braziers and a dim moon. A renderer that lists the lights of each screen tile gains from it, since every light has a
short range. All of it comes from one script and `assets/LanternMarket/scene.json`; no file is from anyone else.

```bash
python3 -I scripts/lanterns/lantern_market.py assets/LanternMarket/scene.json .work/Resources/Models/LanternMarket
bash scripts/pack.sh --record .work/Resources dist LanternMarket
```

- Three cameras differ in how many lights reach a 16-pixel tile at 1200x768. From `Overview`, 17 % of the tiles see
  more than 32 lights, from `Lane` 26 %, and in front of a `Stall` all of them.
- A lantern's light hangs below its paper. Inside, a renderer that traces shadows would keep it dark.
- The moon is a directional light with a dark colour. Both renderers take a file's sun direction and colour, but not
  its strength.
- Two runs in the family image write the same bytes. PNG and glTF bytes depend on Pillow's zlib, so pack it there.

`scripts/tests/test_lantern_market.py` checks the triangles, the lights, the cameras and that two runs agree. Its files sit in
no commit, so the asset is release-only (`source` is `null`).

## Compressing a GLB's meshes with gltfpack

`scripts/meshopt/gltfpack_glb.py` stores a binary glTF's vertex and index data with `EXT_meshopt_compression`, which
BeschleunigerBallett's loader (both renderers) decodes. `source.lock` pins the published archive the GLB comes from,
`encoder.lock` meshoptimizer's source release: its gltfpack binaries are x86_64 only, so the converter builds gltfpack
from it with the image's `clang++` and `-ffp-contract=off`, and refuses a build that does not report the pinned
version. `gltfpack.json` holds the options, the extensions the output may require and the copyright.

```bash
fetch=third_party/ANTfrastructure/linux/scripts/lib/fetch-data-lock.py
python3 -I "$fetch" --lock assets/Colosseum-web/source.lock --dest .work/in --extract
python3 -I "$fetch" --lock assets/Colosseum-web/encoder.lock --dest .work/in
python3 -I scripts/meshopt/gltfpack_glb.py .work/in assets/Colosseum-web .work/Resources/Models/Colosseum-web
bash scripts/pack.sh --record .work/Resources dist Colosseum-web
```

- `-vpf -vtf -vp 16 -vt 16`: positions and UVs stay floats. gltfpack's defaults quantize positions to one 14-bit grid
  over the scene, which an 8 km ground makes half a metre, and UVs to 12 bits, which tiling UVs up to 508 cannot take;
  it warned of 161 % and 64 % error. Any gltfpack warning fails the conversion. The floats are not lossless: `-c` and
  `-cc` round them to `bits + 1` mantissa bits, `-cc` with one exponent per axis and mesh. 14 bits moved coplanar
  faces of the Colosseum's pavilions apart in the golden frame; 16 bits keeps them. Normals take gltfpack's 8-bit
  default: 10 bits changed as many pixels.
- `-cc` over `-c`: 25.1 against 26.8 MB for `Colosseum-web.glb` at 16 bits. `-cz` writes `KHR_meshopt_compression`,
  which the loader does not read, so `required` refuses it.
- `-ke` keeps the scene's `extras.active_camera`. gltfpack drops `asset.copyright` always, so the converter writes
  `gltfpack.json`'s back, and puts the exporter's name before gltfpack's in `asset.generator`.
- The textures are copied byte for byte (gltfpack's `-tc` and `-tw` need its BasisU and WebP build).
- The output is compared with its source and refused when it differs: the image bytes, the samplers, the material
  names, the triangles and attribute names per material over every instance, the scene's extras, each camera and
  punctual light by its node's name (what it is and where, without its own name, which gltfpack drops) and the drawn
  bounds. `gltfpack-report.json` records the source and encoder hashes, the compiler, the options, both GLBs' sizes
  and hashes, and gltfpack's own report.

Clean runs in the family image give the same archive, and a GCC build of gltfpack writes the same GLB as the clang
build. Its input is release-only, so the asset is too (`source` is `null`).
`scripts/tests/test_gltfpack_glb.py` checks the credit, the comparison and both pins with a stand-in for gltfpack.
