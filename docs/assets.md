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
| `scripts/release-files.sh` | `release-files.sh <Resources dir> <name> <out dir>`: the exact flat payload in `<out>/<name>-v<N>/`: archive, metadata copy and `SHA256SUMS`, with no local notes file |
| `scripts/lib/asset-spec.sh` | One asset-specific path and missing-file verdict shared by fetch, pack and release |
| `scripts/check.py` | Validates every `asset.json` and that the table under [The assets](#the-assets) lists it |
| `scripts/check.sh` | The push check (`check.yml`): `check.py`, Python unit and workflow tests, and the shell suites on the family image's CPython |
| `.github/workflows/release.yml` | A read-only producer uploads `asset-<name>` on tags and manual dispatch; only a tag push calls the shared finalizer |

Initialize `third_party/ANTfrastructure` before running `scripts/check.sh` in a fresh checkout.

## The assets

| Asset | What | License | Release |
| --- | --- | --- | --- |
| `Ajax` | Bust of Ajax, a 60,000-triangle scan | unknown | `Ajax-v1` |
| `bmw` | Mike Pan's BMW, cleaned up by Morgan McGuire | CC0 1.0 | `bmw-v1` |
| `buddha` | Stanford's Happy Buddha scan | Stanford 3D Scanning Repository | `buddha-v1` |
| `bunny` | Stanford bunny scan | Stanford 3D Scanning Repository | `bunny-v1` |
| `Colosseum` | The Roman Colosseum with arena show and surroundings, a Blender scene with MaterialCraft textures | CC BY 4.0 | `Colosseum-v1` |
| `Colosseum-gltf` | `Colosseum` as glTF 2.0 with baked tiling textures, for real-time renderers | CC BY 4.0 | `Colosseum-gltf-v1` |
| `Colosseum-ktx2` | `Colosseum-gltf` with UASTC KTX2 textures, which GPUs sample as BC7, ETC2 or ASTC blocks | CC BY 4.0 | `Colosseum-ktx2-v1` |
| `Colosseum-web` | A lighter glTF `Colosseum` for web browsers, its meshes compressed by gltfpack | CC BY 4.0 | `Colosseum-web-v2` |
| `CornellBox` | Eight Cornell Box scenes | CC BY 3.0 | `CornellBox-v1` |
| `crytek-sponza` | Crytek's Sponza atrium, textured | CC BY 3.0 | `crytek-sponza-v1` |
| `detection-frames` | Fifty labelled photos with and without cats, for OxidANT's detector tests | CC0 1.0, public domain, CC BY | `detection-frames-v1` |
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
- `detection-frames` holds photos from Wikimedia Commons, each under its own licence. Its `ATTRIBUTION.md` names page,
  author, licence and changes per photo.
- The `Colosseum` assets, the sky, `detection-frames` and the `LanternMarket` are release-only: their releases are the only copy of their
  files ([conversions](converters.md#converting-a-blender-scene-to-gltf)).

| Asset | Archive | Unpacked |
| --- | --- | --- |
| `Ajax` | 1.2 MiB | 4.1 MiB |
| `bmw` | 2.8 MiB | 29.0 MiB |
| `buddha` | 13.9 MiB | 86.7 MiB |
| `bunny` | 1.5 MiB | 12.8 MiB |
| `Colosseum` | 73.0 MiB | 302.9 MiB |
| `Colosseum-gltf` | 117.3 MiB | 275.1 MiB |
| `Colosseum-ktx2` | 118.3 MiB | 276.3 MiB |
| `Colosseum-web` | 15.1 MiB | 24.0 MiB |
| `CornellBox` | 0.1 MiB | 1.1 MiB |
| `crytek-sponza` | 27.7 MiB | 47.2 MiB |
| `detection-frames` | 17.9 MiB | 17.9 MiB |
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

One asset per release, tagged `<name>-v<N>`, carries `<name>.tar.xz`, `<name>.asset.json` and
`SHA256SUMS` at `https://github.com/Kataglyphis/AssetANT/releases/download/<name>-v<N>/<name>.tar.xz`.
Consumers change one lock line per version.

For a source-backed version, record and check the bytes, then commit and push its tag:

```bash
bash scripts/fetch-source.sh <name> .work/src          # or any checkout of source.repository at source.commit
bash scripts/pack.sh --record .work/src/Resources dist <name>   # writes sha256 and unpacked into asset.json
docker run --rm -v "$PWD:/workspace" -w /workspace ghcr.io/kataglyphis/kataglyphis_beschleuniger:latest bash scripts/check.sh
git commit -am "<name>: v<N>" && git tag <name>-v<N> && git push origin develop <name>-v<N>
```

The producer checks out the tag and records its full HEAD. It always fetches and repacks a
source-backed asset, even when a release exists. A release-only asset instead downloads its
complete existing release. Both paths upload flat `dist/<tag>/` as `asset-<name>`. Manual dispatch
uploads that artifact too, but has no finalizer and publishes nothing.

Only a tag push calls [shared release finalization](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/data-repositories.md#shared-release-finalization).
It verifies an existing release or creates an absent source-backed one, then verifies the complete
payload and deterministic notes. Drafts and mismatches fail without upload, edit, delete or repair.
`scripts/release-files.sh` writes no notes; the shared layer owns them.

### Release-only publication

Release-only producers require a complete, existing, non-draft release. They never invent a source,
create a missing tag, or repair drafts or mismatches; absence fails here.

Use this ordering for a new release-only version:

1. Build, record, check, and commit the final `asset.json`.
2. Push the commit and `<name>-v<N>` so the tag exists remotely. The first run is expected to fail at
   the release-only existing-release guard. Let it finish; absence does not relax the shared contract.
3. In a clean checkout of that exact tag, with the candidate's `<Resources dir>` available, initialize the
   pinned hub, authenticate `gh`, and run:

   ```bash
   bash scripts/release-files.sh <Resources dir> <name> dist
   FULL_COMMIT="$(git rev-parse HEAD)"
   DATA_ITEM_TAG="<name>-v<N>"
   python3 -I third_party/ANTfrastructure/shared/python/release_data_item.py \
     --kind asset --root . --tag "${DATA_ITEM_TAG}" --revision "${FULL_COMMIT}" \
     --payload "dist/${DATA_ITEM_TAG}" --repo Kataglyphis/AssetANT --publish
   ```

   `--publish` is explicit. It requires the remote tag to peel to `FULL_COMMIT` and uses `--verify-tag`
   on creation. It checks the complete payload, verifies an existing release or creates an absent one,
   then verifies the result. Never bypass these absence and post-publication checks with a direct release command.
4. Rerun the tag workflow for CI verification, or rely on post-publish verification.

## Adding or changing an asset

1. Its files must sit in a public commit: `source` names the repository, commit and directory
   (`Resources/...`, as `pack.sh` takes a `Resources` directory). A scene that exists nowhere
   else may instead be release-only: `source` is `null`. `pack.sh` packs it from
   `<Resources dir>/Models/<name>`, and `fetch-source.sh` refuses it. Follow
   [Release-only publication](#release-only-publication); never invent a source or repair a mismatch.
   Its release is the only copy of its files (`Colosseum`).
2. Write `assets/<name>/asset.json` with every field. `license` and `attribution` are what can be
   shown, from a license file, the files' own headers or the place they came from, and `unknown`
   otherwise, never a guess; `notes` says how it was established.
3. `pack.sh --record`, then release it as above. A changed asset is `version` + 1 and a new tag; a
   published archive is never replaced, because every consumer's lock pins its hash.
4. Add it to the table under [The assets](#the-assets); `check.py` fails until it is there.

## Converter guides

The independent converter settings, commands, reproducibility limits and tests live in
[Converter guides](converters.md).

## Using an asset

Pin the archive in a lock file, one line per asset, `<sha256>  <file>  <url>` (the format of
OxidANT's `models.lock`), and check the hash after every download. The reference is
BeschleunigerBallett's [assets.lock](https://github.com/Kataglyphis/BeschleunigerBallett/blob/develop/Resources/assets.lock) and [FetchAssets.cmake](https://github.com/Kataglyphis/BeschleunigerBallett/blob/develop/cmake/FetchAssets.cmake): the configure
downloads through a per-user cache keyed by the hash, extracts into `Resources/Models`, and leaves a
stamp so the next configure does nothing. What every fetcher checks, the stamp included:
[`data-repositories.md` § The lock](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/data-repositories.md#the-lock).
