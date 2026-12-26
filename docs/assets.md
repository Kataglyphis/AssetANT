# Assets: the layout, an archive, and how one is released

This page lists the assets with their sizes and license terms, and packs, releases, adds and uses them.
Why scenes live outside the code, and the lock every consumer keeps:
[`data-repositories.md`](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/data-repositories.md).

## Layout

| Path | What |
| --- | --- |
| `assets/<name>/asset.json` | One asset: `name` (its directory, and the archive's top-level directory), `version` (its release is `<name>-v<version>`), `file`, `sha256` and `unpacked` (written by `pack.sh --record`), `summary`, `license`, `attribution`, `origin`, `notes`, and `source`: the repository, commit and directory it is packed from |
| `assets/<name>/prior-release.lock` | Optional, pinned prior archive used as the reproducible source when the original Git blobs no longer exist |
| `assets/<name>/licenses/` | Optional, verified original license texts and provenance included beside the asset |
| `scripts/pack.sh` | `pack.sh [--record] <Resources dir> <out dir> [name ...]`: one reproducible archive per asset plus `SHA256SUMS`; fails when an archive does not hash to its `asset.json` |
| `scripts/fetch-source.sh` | `fetch-source.sh <name> <dir>`: a sparse, blob-less checkout of the commit `source` pins, with only that directory |
| `scripts/release-files.sh` | `release-files.sh <Resources dir> <name> <out dir>`: a release's files in `<out>/<name>-v<N>/`, its notes in `<out>/<name>-v<N>.md` |
| `scripts/lib/asset-spec.sh` | One asset-specific path and missing-file verdict shared by fetch, pack and release |
| `assets/<name>/export-gltf.json` | Optional: the glTF export's settings |
| `scripts/blender/export_gltf.py` | Runs inside Blender: bakes a scene's box-projected and procedural materials into tiling textures and exports glTF 2.0 ([below](#converting-a-blender-scene-to-gltf)) |
| `assets/<name>/cubemap.json` | Optional: the HDRI's URL and SHA-256, and the cube-face settings |
| `scripts/cubemap/equirect_to_cubemap.py` | Six sRGB PNG cube faces from an equirectangular Radiance HDR ([below](#converting-an-hdri-to-cube-faces)) |
| `assets/<name>/ktx2.json`, `source.lock`, `encoder.lock` | Optional: the KTX2 conversion's settings, and the hub data locks of its source and encoder |
| `scripts/ktx2/gltf_to_ktx2.py` | A glTF's images as UASTC KTX2 with mip chains and Zstandard, named by `KHR_texture_basisu` alone ([below](#converting-gltf-textures-to-ktx2)) |
| `assets/<name>/gltfpack.json`, `source.lock`, `encoder.lock` | Optional: the gltfpack options, and the hub data locks of its source GLB and meshoptimizer |
| `scripts/meshopt/gltfpack_glb.py` | A binary glTF's meshes compressed by gltfpack (`EXT_meshopt_compression`), checked against its source ([below](#compressing-a-glbs-meshes-with-gltfpack)) |
| `assets/<name>/coplanar.json` | Optional: the scene file whose faces must not lie on each other, the limits, and the step they are moved by |
| `scripts/coplanar/coplanar_faces.py` | Lists the faces of a glTF scene that share a plane; `pack.sh` refuses an asset with a `coplanar.json` when there is one ([below](#moving-faces-apart-that-lie-on-each-other)) |
| `scripts/coplanar/separate_faces.py` | Moves such faces a few millimetres apart |
| `assets/<name>/scene.json` | Optional: what a generated scene consists of |
| `scripts/lanterns/lantern_market.py` | Writes the `LanternMarket` scene from its `scene.json` ([below](#generating-the-lantern-market)) |
| `scripts/check.py` | Validates every `asset.json` and that the table under [The assets](#the-assets) lists it |
| `scripts/check.sh` | The push check (`check.yml`): `check.py`, the Python tests and the asset-spec suite, on the family image's CPython only |
| `.github/workflows/release.yml` | A tag `<name>-v<N>` packs that asset from its pinned source and publishes the release |

Initialize `third_party/ANTfrastructure` before running `scripts/check.sh` in a fresh checkout.

## The assets

| Asset | What | License | Release |
| --- | --- | --- | --- |
| `Ajax` | Bust of Ajax, a 60,000-triangle scan | unknown | `Ajax-v1` |
| `bmw` | Mike Pan's BMW, cleaned up by Morgan McGuire | CC0 1.0 | `bmw-v1` |
| `buddha` | Stanford's Happy Buddha scan | Stanford 3D Scanning Repository | `buddha-v1` |
| `bunny` | Stanford bunny scan | Stanford 3D Scanning Repository | `bunny-v1` |
| `Colosseum` | The Roman Colosseum with arena show and surroundings, a Blender scene with MaterialCraft textures | CC BY 4.0 | `Colosseum-v1` |
| `Colosseum-gltf` | `Colosseum` as glTF 2.0 with baked tiling textures, for real-time renderers | CC BY 4.0 | `Colosseum-gltf-v2` |
| `Colosseum-ktx2` | `Colosseum-gltf` with UASTC KTX2 textures, which GPUs sample as BC7, ETC2 or ASTC blocks | CC BY 4.0 | `Colosseum-ktx2-v2` |
| `Colosseum-web` | A lighter glTF `Colosseum` for web browsers, its meshes compressed by gltfpack | CC BY 4.0 | `Colosseum-web-v3` |
| `CornellBox` | Eight Cornell Box scenes | CC BY 3.0 | `CornellBox-v1` |
| `crytek-sponza` | Crytek's Sponza atrium, textured | CC BY 3.0 | `crytek-sponza-v1` |
| `Dinosaurs` | Two dinosaur skeletons on a ground plane | unknown | `Dinosaurs-v1` |
| `JurassicPark` | A mosquito in amber | CC BY 4.0 | `JurassicPark-v2` |
| `kloofendal_43d_clear_puresky` | A clear midday sky as six cube faces, from Greg Zaal's Poly Haven HDRI | CC0 1.0 | `kloofendal_43d_clear_puresky-v1` |
| `LanternMarket` | A generated night market under 193 small lights | CC0 1.0 | `LanternMarket-v1` |
| `mori_knob` | Yasutoshi Mori's material test orb | CC BY 4.0 | `mori_knob-v1` |
| `Pillum` | Small textured scene 'PilumPainting' | unknown | `Pillum-v1` |
| `sibenik` | Sibenik cathedral interior, textured | CC BY-NC | `sibenik-v1` |
| `sportsCar` | Yasutoshi Mori's sports car | CC BY 4.0 | `sportsCar-v1` |
| `StanfordDragon` | Stanford's Chinese dragon scan | Stanford 3D Scanning Repository | `StanfordDragon-v1` |
| `Sulo` | A grandfather clock, a wine glass and a sword, with their Blender source | Sulo456's permission | `Sulo-v1` |

Read the terms behind each license, and the sizes, in [Licenses and sizes](#licenses-and-sizes) before you use an asset.

## Licenses and sizes

Each `asset.json` says how its license was established.

- `Ajax`, `Dinosaurs` and `Pillum` are `unknown`: no license or credit came with them. Settle each
  before relying on it.
- `Sulo` is published with [Sulo456](https://github.com/Sulo456)'s permission and carries no open
  license. Reuse beyond the Kataglyphis projects needs his consent.
- `sibenik` is non-commercial. The three Stanford scans may not be used commercially without
  Stanford's permission.
- The `Colosseum` assets, the sky and the `LanternMarket` are release-only: their releases are the only copy of their
  files ([conversions](#converting-a-blender-scene-to-gltf)).

| Asset | Archive | Unpacked |
| --- | --- | --- |
| `Ajax` | 1.2 MiB | 4.1 MiB |
| `bmw` | 2.8 MiB | 29.0 MiB |
| `buddha` | 13.9 MiB | 86.7 MiB |
| `bunny` | 1.5 MiB | 12.8 MiB |
| `Colosseum` | 73.0 MiB | 302.9 MiB |
| `Colosseum-gltf` | 117.3 MiB | 275.5 MiB |
| `Colosseum-ktx2` | 118.3 MiB | 276.8 MiB |
| `Colosseum-web` | 16.0 MiB | 25.7 MiB |
| `CornellBox` | 0.1 MiB | 1.1 MiB |
| `crytek-sponza` | 27.7 MiB | 47.2 MiB |
| `Dinosaurs` | 3.8 MiB | 26.0 MiB |
| `JurassicPark` | 0.4 MiB | 1.5 MiB |
| `kloofendal_43d_clear_puresky` | 0.5 MiB | 0.5 MiB |
| `LanternMarket` | 1.7 MiB | 2.7 MiB |
| `mori_knob` | 0.1 MiB | 0.9 MiB |
| `Pillum` | 0.6 MiB | 0.6 MiB |
| `sibenik` | 1.5 MiB | 5.9 MiB |
| `sportsCar` | 2.1 MiB | 15.6 MiB |
| `StanfordDragon` | 11.1 MiB | 69.0 MiB |
| `Sulo` | 51.2 MiB | 217.3 MiB |

## Dependency updates

`bash scripts/renovate-local.sh` reports what is behind, and `--apply` updates GitHub Actions and
the submodule gitlinks through the hub's Renovate driver, from Linux or WSL. `--apply` initializes a
missing hub submodule; a report and `--apply --dry-run` need it initialized first. A non-zero exit is a
refused update. The driver's rules:
[`dependency-updates.md`](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/dependency-updates.md).

The `source.commit` and archive checksum in each `asset.json` describe the exact bytes released.
Changing them requires fetching the source, packing, recording its new hash and passing
`scripts/check.sh` and release verification. A general dependency bump cannot infer those bytes.

## An archive

`<name>.tar.xz` unpacks to `<name>/`: the source directory as it is at `source.commit`, plus
`ATTRIBUTION.txt`, written from `asset.json`. When
`assets/<name>/licenses/` exists, its files travel in the archive's `LICENSES/` directory.

The bytes depend on the content alone: GNU tar in `gnu` format, entries sorted by name, mtime 0,
owner and group 0, modes 644 and 755, no xattrs or ACLs, then `xz -9` on one thread. Debian and
Ubuntu pack the same hashes, under any umask, from a full clone or a `fetch-source.sh` checkout.

### The first 14 are not repacked

Their `source.commit` is BeschleunigerBallett's `c610c76`, from before the family's history
rewrite. The rewrite dropped every file of 500 KB or more that no branch held, the
scenes among them, so neither `fetch-source.sh` nor `release.yml` can rebuild these archives. They
stay as published; their `source` records where they were packed from. A new asset needs a source
that still exists: a public commit that holds its files, often the author's own repository.
For a corrected successor, `prior-release.lock` can instead pin the published archive by SHA-256;
the shared ANTfrastructure fetcher verifies and safely extracts it before the old generated
attribution is replaced. `JurassicPark-v2` uses this path, preserving the model bytes while adding
its newly verified original license. Its notice records the exact source and comparison evidence.

## Releasing

One release per asset version, tag `<name>-v<N>`, carrying `<name>.tar.xz`, `<name>.asset.json`
and `SHA256SUMS`, at `https://github.com/Kataglyphis/AssetANT/releases/download/<name>-v<N>/<name>.tar.xz`.
One release per asset, not one bundle, so a consumer's lock moves one line when one asset changes.

```bash
bash scripts/fetch-source.sh <name> .work/src          # or any checkout of source.repository at source.commit
bash scripts/pack.sh --record .work/src/Resources dist <name>   # writes sha256 and unpacked into asset.json
docker run --rm -v "$PWD:/workspace" -w /workspace ghcr.io/kataglyphis/kataglyphis_beschleuniger:latest bash scripts/check.sh
git commit -am "<name>: v<N>" && git tag <name>-v<N> && git push origin develop <name>-v<N>
```

`release.yml` then repacks the asset from its pinned source on an `ubuntu-26.04` runner (no
container) and publishes it only when the archive hashes to `asset.json`'s `sha256`. A release
that already exists is checked, never replaced. To publish by hand, from the same files:

```bash
bash scripts/release-files.sh <Resources dir> <name> dist
gh release create <name>-v<N> dist/<name>-v<N>/* --title <name>-v<N> --notes-file dist/<name>-v<N>.md
```

## Adding or changing an asset

1. Its files must sit in a public commit: `source` names the repository, commit and directory
   (`Resources/...`, as `pack.sh` takes a `Resources` directory). A scene that exists nowhere
   else may instead be **release-only**: `source` is `null`, `pack.sh` packs it from
   `<Resources dir>/Models/<name>`, `fetch-source.sh` refuses it, and it is published by hand with
   `release-files.sh` and `gh release create` before its tag reaches `release.yml`, which then only
   checks the published archive's hash. Its release is the only copy of its files (`Colosseum`).
2. Write `assets/<name>/asset.json` with every field. `license` and `attribution` are what can be
   shown, from a license file, the files' own headers or the place they came from, and `unknown`
   otherwise, never a guess; `notes` says how it was established.
3. `pack.sh --record`, then release it as above. A changed asset is `version` + 1 and a new tag; a
   published archive is never replaced, because every consumer's lock pins its hash.
4. Add it to the table under [The assets](#the-assets); `check.py` fails until it is there.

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

The bake runs on the CPU when Cycles finds no GPU. The output is not byte-reproducible across Blender builds, so a converted asset is release-only (`source` is `null`): pack it
from `Resources/Models/<name>` with `pack.sh --record` and publish it by hand. The `NOTICE.txt` in its `licenses` folder names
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
the asset is still release-only (`source` is `null`), published by hand.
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
so the asset is too (`source` is `null`), published by hand. `scripts/tests/test_gltf_to_ktx2.py` checks the rewrite, the colour spaces and both pins with a stand-in for `ktx`.

## Moving faces apart that lie on each other

Where two faces share a plane, the draw order decides which one shows, and rounding lets both through in slivers. In
the Colosseum the seats and the floors of the two boxes of honour did so, and thousands of hidden faces besides.
`scripts/coplanar/separate_faces.py` takes the archive `source.lock` pins and writes the same scene without such pairs;
`coplanar.json` holds the limits.

```bash
fetch=third_party/ANTfrastructure/linux/scripts/lib/fetch-data-lock.py
python3 -I "$fetch" --lock assets/Colosseum-gltf/source.lock --dest .work/in --extract
python3 -I scripts/coplanar/separate_faces.py .work/in assets/Colosseum-gltf .work/Resources/Models/Colosseum-gltf
bash scripts/pack.sh --record .work/Resources dist Colosseum-gltf
```

- A pair is two triangles that face the same way, at most 1 mm apart over a common part of more than 1 cm². Faces that
  look at each other, a box on a floor, are hidden by the box and stay.
- The face in front stays. On one plane the one drawn last stays, which is the one both BeschleunigerBallett renderers
  showed. The other sinks by `step` into its body, less for small parts, and its neighbours stretch with it.
- In a row of overlapping blocks of one material every second one sinks, so the row does not turn into stairs.
- `step` is 5 mm in `Colosseum-gltf`. `Colosseum-web` takes 8 mm and tighter limits, since packing rounds it afterwards.
- After the first round only the smaller face of a pair moves, outwards when it is the one in front. The script looks
  again until no pair is left, and fails after 12 rounds.
- Triangles, normals, UVs, materials, textures and nodes stay. `coplanar-report.json` lists what lay on what, each
  round, and the farthest any corner moved.
- `pack.sh` measures every asset that has a `coplanar.json` and packs none with a pair. It needs NumPy, so pack these
  in the family image. `python3 scripts/coplanar/coplanar_faces.py <scene>` lists the pairs of any glTF.

`scripts/tests/test_coplanar.py` checks both scripts on boxes.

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
no commit, so the asset is release-only (`source` is `null`), published by hand.

## Using an asset

Pin the archive in a lock file, one line per asset, `<sha256>  <file>  <url>` (the format of
OxidANT's `models.lock`), and check the hash after every download. The reference is
BeschleunigerBallett's [assets.lock](https://github.com/Kataglyphis/BeschleunigerBallett/blob/develop/Resources/assets.lock) and [FetchAssets.cmake](https://github.com/Kataglyphis/BeschleunigerBallett/blob/develop/cmake/FetchAssets.cmake): the configure
downloads through a per-user cache keyed by the hash, extracts into `Resources/Models`, and leaves a
stamp so the next configure does nothing. What every fetcher checks, the stamp included:
[`data-repositories.md` § The lock](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/data-repositories.md#the-lock).

## Compressing a GLB's meshes with gltfpack

`scripts/meshopt/gltfpack_glb.py` stores a binary glTF's vertex and index data with `EXT_meshopt_compression`, which
BeschleunigerBallett's loader (both renderers) decodes. `source.lock` pins the published archive the GLB comes from,
`encoder.lock` meshoptimizer's source release: its gltfpack binaries are x86_64 only, so the converter builds gltfpack
from it with the image's `clang++` and `-ffp-contract=off`, and refuses a build that does not report the pinned
version. `gltfpack.json` holds the options, the extensions the output may require and the copyright.

```bash
fetch=third_party/ANTfrastructure/linux/scripts/lib/fetch-data-lock.py
python3 -I "$fetch" --lock assets/Colosseum-web/source.lock --dest .work/in --extract
python3 -I scripts/coplanar/separate_faces.py .work/in assets/Colosseum-web .work/apart/Colosseum-web
python3 -I "$fetch" --lock assets/Colosseum-web/encoder.lock --dest .work/apart
python3 -I scripts/meshopt/gltfpack_glb.py .work/apart assets/Colosseum-web .work/Resources/Models/Colosseum-web
bash scripts/pack.sh --record .work/Resources dist Colosseum-web
```

- `-vpf -vtf -vp 16 -vt 16`: positions and UVs stay floats. gltfpack's defaults quantize positions to one 14-bit grid
  over the scene, which an 8 km ground makes half a metre, and UVs to 12 bits, which tiling UVs up to 508 cannot take;
  it warned of 161 % and 64 % error. Any gltfpack warning fails the conversion. The floats are not lossless: `-c` and
  `-cc` round them to `bits + 1` mantissa bits, `-cc` with one exponent per axis and mesh. 14 bits moved coplanar
  faces of the Colosseum's pavilions apart in the golden frame; 16 bits kept them. Normals take gltfpack's 8-bit
  default: 10 bits changed as many pixels.
- `-c` over `-cc`, since v3: `Colosseum-web.glb` has 26.9 MB instead of 25.1. With one exponent per axis and a merged
  mesh, `-cc` rounds by up to 8 mm and brought 74 to 199 pairs of faces back onto one plane; `-c` rounds by 2 to
  4 mm. `-cz` writes `KHR_meshopt_compression`,
  which the loader does not read, so `required` refuses it.
- `-ke` keeps the scene's `extras.active_camera`. gltfpack drops `asset.copyright` always, so the converter writes
  `gltfpack.json`'s back, and puts the exporter's name before gltfpack's in `asset.generator`.
- `gltfpack.json`'s asset has a `coplanar.json`, so the input is the scene `separate_faces.py` wrote, proved by its
  report's hashes. Packing rounds positions, so the converter unpacks its own output and fails when two faces share a
  plane again, by the limits under `packed` in `coplanar.json`. `width` leaves out strips under 1 mm: neighbours that
  meet at an edge reach over each other by the rounding, along the whole edge. `gltfpack-report.json` says so for the packed file's hash, and `pack.sh` reads it there.
- The textures are copied byte for byte (gltfpack's `-tc` and `-tw` need its BasisU and WebP build).
- The output is compared with its source and refused when it differs: the image bytes, the samplers, the material
  names, the triangles and attribute names per material over every instance, the scene's extras, each camera and
  punctual light by its node's name (what it is and where, without its own name, which gltfpack drops) and the drawn
  bounds. `gltfpack-report.json` records the source and encoder hashes, the compiler, the options, both GLBs' sizes
  and hashes, and gltfpack's own report.

Clean runs in the family image give the same archive, and a GCC build of gltfpack writes the same GLB as the clang
build. Its input is release-only, so the asset is too (`source` is `null`), published by hand.
`scripts/tests/test_gltfpack_glb.py` checks the credit, the comparison and both pins with a stand-in for gltfpack.
