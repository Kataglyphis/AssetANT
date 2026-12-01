<div align="center">
  <a href="https://jonasheinle.de">
    <img src="https://raw.githubusercontent.com/Kataglyphis/AssetANT/develop/images/logo.svg" alt="AssetANT logo: an ant in the Cornell box" width="200" />
  </a>

  <h1>AssetANT</h1>

  <h4>3D scenes and textures for the Kataglyphis projects, one reproducible archive per release, pinned by SHA-256.</h4>
</div>

<!-- readme-badges:start -->
<table align="center">
<tr><td align="right"><b>Build</b></td><td><a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/check.yml"><img alt="Check" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/check.yml?branch=develop&amp;label=Check&amp;style=flat-square"></a></td></tr>
<tr><td align="right"><b>Release</b></td><td><a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/release.yml"><img alt="Release" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/release.yml?branch=develop&amp;label=Release&amp;style=flat-square"></a></td></tr>
<tr><td align="right"><b>Quality</b></td><td><a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/submodule-pins.yml"><img alt="Submodule pins" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/submodule-pins.yml?branch=develop&amp;label=Submodule%20pins&amp;style=flat-square"></a> <a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/code-quality-report.yml"><img alt="Code quality" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/code-quality-report.yml?branch=develop&amp;label=Code%20quality&amp;style=flat-square"></a> <a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/mutation-gates.yml"><img alt="Mutation gates" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/mutation-gates.yml?branch=develop&amp;label=Mutation%20gates&amp;style=flat-square"></a> <a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/python-static.yml"><img alt="Python static" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/python-static.yml?branch=develop&amp;label=Python%20static&amp;style=flat-square"></a> <a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/lint-gates.yml"><img alt="Quality gates" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/lint-gates.yml?branch=develop&amp;label=Quality%20gates&amp;style=flat-square"></a></td></tr>
<tr><td align="right"><b>Security</b></td><td><a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/renovate-entrypoint.yml"><img alt="Renovate" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/renovate-entrypoint.yml?branch=develop&amp;label=Renovate&amp;style=flat-square"></a></td></tr>
<tr><td align="right"><b>Tools</b></td><td><a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/python-refactor.yml"><img alt="Refactor preview" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/python-refactor.yml?branch=develop&amp;label=Refactor%20preview&amp;style=flat-square"></a></td></tr>
<tr><td align="right"><b>Community</b></td><td><a href="https://github.com/Kataglyphis/AssetANT"><img alt="Top language" src="https://img.shields.io/github/languages/top/Kataglyphis/AssetANT?style=flat-square"></a> <a href="https://www.youtube.com/channel/UC3LZiH4sZzzaVBCUV8knYeg"><img alt="YouTube" src="https://img.shields.io/badge/YouTube-Kataglyphis-FF0000?logo=youtube&amp;logoColor=white&amp;style=flat-square"></a> <a href="https://twitter.com/Cataglyphis_"><img alt="X" src="https://img.shields.io/badge/X-@Cataglyphis__-000000?logo=x&amp;logoColor=white&amp;style=flat-square"></a> <a href="https://www.paypal.com/donate/?hosted_button_id=BX9AVVES2P9LN"><img alt="Donate" src="https://img.shields.io/badge/Donate-PayPal-00457C?logo=paypal&amp;logoColor=white&amp;style=flat-square"></a></td></tr>
</table>
<!-- readme-badges:end -->

[**Releases**](https://github.com/Kataglyphis/AssetANT/releases)

The Kataglyphis family's 3D scenes, kept apart from the code that renders them. Each scene's
metadata (where it came from, its license and credit, the SHA-256 of its archive) is in git here;
the files themselves are a GitHub release asset, one `<name>.tar.xz` per release. A consumer pins
each archive's URL and SHA-256 in a lock file and fetches it at build time, so no scene sits in its
working tree. [BeschleunigerBallett](https://github.com/Kataglyphis/BeschleunigerBallett) is the
first: it tracked these 14 scenes (518 MiB of its 633 MiB) until 2026-10-17, and the family's
history rewrite of that day took them out of its history too, so these releases are their only copy
([docs/assets.md](docs/assets.md#the-first-14-are-not-repacked)). [ModelANT](https://github.com/Kataglyphis/ModelANT)
does the same for the family's machine-learning models.

## Highlights

- **One release per asset version**, tag `<name>-v<N>`: a consumer's lock moves one line when one asset changes.
- **Reproducible archives**: sorted entries, mtime 0, owner 0, `xz -9` on one thread; Debian 13 and Ubuntu 26.04 pack the same hashes.
- **Never replaced**: a changed asset is a new version, and `release.yml` checks a published release instead of overwriting it.
- **The credit travels with the files**: every archive carries `ATTRIBUTION.txt`, written from its `asset.json`.
- **No license is guessed**: what was not found is `unknown`, and `notes` says how each one was established.
- **Checked on every push**: `scripts/check.sh` validates every `asset.json` and the Bash spec contract in the family image; ANTfrastructure's lint workflow checks every tracked shell script and rejects duplicated blocks.

## The assets

| Asset | What | License | Archive | Unpacked | Release |
| --- | --- | --- | --- | --- | --- |
| `Ajax` | Bust of Ajax, a 60,000-triangle scan | unknown | 1.2 MiB | 4.1 MiB | `Ajax-v1` |
| `bmw` | Mike Pan's BMW, cleaned up by Morgan McGuire | CC0 1.0 | 2.8 MiB | 29.0 MiB | `bmw-v1` |
| `buddha` | Stanford's Happy Buddha scan | Stanford 3D Scanning Repository | 13.9 MiB | 86.7 MiB | `buddha-v1` |
| `bunny` | Stanford bunny scan | Stanford 3D Scanning Repository | 1.5 MiB | 12.8 MiB | `bunny-v1` |
| `Colosseum` | The Roman Colosseum with arena show and surroundings, a Blender scene with MaterialCraft textures | CC BY 4.0 | 73.0 MiB | 302.9 MiB | `Colosseum-v1` |
| `Colosseum-gltf` | `Colosseum` as glTF 2.0 with baked tiling textures, for real-time renderers | CC BY 4.0 | 117.3 MiB | 275.1 MiB | `Colosseum-gltf-v1` |
| `Colosseum-ktx2` | `Colosseum-gltf` with UASTC KTX2 textures, which GPUs sample as BC7, ETC2 or ASTC blocks | CC BY 4.0 | 118.3 MiB | 276.3 MiB | `Colosseum-ktx2-v1` |
| `Colosseum-web` | A lighter glTF `Colosseum` for web browsers, its meshes compressed by gltfpack | CC BY 4.0 | 15.1 MiB | 24.0 MiB | `Colosseum-web-v2` |
| `CornellBox` | Eight Cornell Box scenes | CC BY 3.0 | 0.1 MiB | 1.1 MiB | `CornellBox-v1` |
| `crytek-sponza` | Crytek's Sponza atrium, textured | CC BY 3.0 | 27.7 MiB | 47.2 MiB | `crytek-sponza-v1` |
| `Dinosaurs` | Two dinosaur skeletons on a ground plane | unknown | 3.8 MiB | 26.0 MiB | `Dinosaurs-v1` |
| `JurassicPark` | A mosquito in amber | CC BY 4.0 | 0.4 MiB | 1.5 MiB | `JurassicPark-v2` |
| `kloofendal_43d_clear_puresky` | A clear midday sky as six cube faces, from Greg Zaal's Poly Haven HDRI | CC0 1.0 | 0.5 MiB | 0.5 MiB | `kloofendal_43d_clear_puresky-v1` |
| `mori_knob` | Yasutoshi Mori's material test orb | CC BY 4.0 | 0.1 MiB | 0.9 MiB | `mori_knob-v1` |
| `Pillum` | Small textured scene 'PilumPainting' | unknown | 0.6 MiB | 0.6 MiB | `Pillum-v1` |
| `sibenik` | Sibenik cathedral interior, textured | CC BY-NC | 1.5 MiB | 5.9 MiB | `sibenik-v1` |
| `sportsCar` | Yasutoshi Mori's sports car | CC BY 4.0 | 2.1 MiB | 15.6 MiB | `sportsCar-v1` |
| `StanfordDragon` | Stanford's Chinese dragon scan | Stanford 3D Scanning Repository | 11.1 MiB | 69.0 MiB | `StanfordDragon-v1` |
| `Sulo` | A grandfather clock, a wine glass and a sword, with their Blender source | by [Sulo456](https://github.com/Sulo456), with his permission | 51.2 MiB | 217.3 MiB | `Sulo-v1` |

Each `assets/<name>/asset.json` says how its license was established. **Three are `unknown`**
(`Ajax`, `Dinosaurs`, `Pillum`): no license or credit came with them; settle each before relying on it.
`Sulo` is published with Sulo456's permission (2026-10-17) and carries no open license, so reuse beyond
the Kataglyphis projects needs his consent. `sibenik` is non-commercial, and the three Stanford scans may not be used commercially without Stanford's permission. The `Colosseum` assets and the sky are release-only: their releases are the only copy of their files ([conversions](docs/assets.md#converting-a-blender-scene-to-gltf)).

## Quick start

```bash
git clone --branch develop https://github.com/Kataglyphis/AssetANT.git
cd AssetANT
git submodule update --init third_party/ANTfrastructure
# Every asset.json is complete and the table above lists it, on the family image's pinned CPython.
docker run --rm -v "$PWD:/workspace" -w /workspace \
  ghcr.io/kataglyphis/kataglyphis_beschleuniger:latest bash scripts/check.sh
```

A consumer does not clone this: it pins each archive's URL and SHA-256 in a lock and fetches it
at build time, as [docs/assets.md](docs/assets.md#using-an-asset) shows.

To refresh this repo's tool, workflow and submodule dependencies, run `bash scripts/renovate-local.sh --apply`
from Linux or WSL; [docs/assets.md](docs/assets.md#dependency-updates) has the details.

## Documentation

| Topic | Read |
| --- | --- |
| What each file here does | [docs/assets.md](docs/assets.md#layout) |
| Updating dependencies | [docs/assets.md](docs/assets.md#dependency-updates) |
| What an archive holds, and why its bytes are reproducible | [docs/assets.md](docs/assets.md#an-archive) |
| Why the first 14 archives cannot be repacked | [docs/assets.md](docs/assets.md#the-first-14-are-not-repacked) |
| Releasing an asset | [docs/assets.md](docs/assets.md#releasing) |
| Adding or changing an asset; code reuse rules | [docs/assets.md](docs/assets.md#adding-or-changing-an-asset), [AGENTS.md](AGENTS.md) |
| Using an asset in a consumer | [docs/assets.md](docs/assets.md#using-an-asset) |
| Why scenes live outside the code, and the lock every consumer keeps | [ANTfrastructure: `data-repositories.md`](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/data-repositories.md) |
| CI quality reports, strict duplication checks, Ruff/ty and refactor previews | [Shared quality tooling](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/code-quality-tooling.md) |
| Changes | [CHANGELOG.md](CHANGELOG.md) |

## Contributing and contact

AssetANT is one of the [Kataglyphis repositories](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/repository-family.md),
which share one way to contribute and one contact. Licence: the scripts and metadata are MIT,
see [LICENSE](LICENSE). Every asset is under its own license, in the table above, its
`asset.json` and its archive's `ATTRIBUTION.txt`.
