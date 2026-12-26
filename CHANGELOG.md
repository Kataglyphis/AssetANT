# Changelog

## Unreleased

- `Colosseum-gltf-v2`, `Colosseum-ktx2-v2` and `Colosseum-web-v3`: faces that lay on each other are a few millimetres
  apart, so the steps of the two boxes of honour no longer change with the draw order. No triangle, texture or
  material changed. `Colosseum-web-v3` is packed with gltfpack's `-c`
  instead of `-cc`, which rounded faces back onto one plane.
- `scripts/coplanar/coplanar_faces.py` finds faces on one plane and `separate_faces.py` moves them apart. `pack.sh`
  refuses an asset with a `coplanar.json` whose faces lie on each other.
- The flags of the lint gates stand once, in `quality-report.toml`. The push hook and a run by hand now check
  copied code too, as CI does.
- Remove `.github/actionlint.yaml`: the hub's lint gate brings the runner labels.
- Add `LanternMarket`, a generated night market under 193 lights of short range, and
  `scripts/lanterns/lantern_market.py`, which writes it from `scene.json`. It is not released yet.
- CodeQL scans the Python and workflow files each week and on demand, through the hub's `codeql.yml`, as the
  family's other code repositories do.
- CI follows the family's three tiers. Pull requests and pushes to `develop` or `main` run `check.yml`
  and the sub-minute gates, and pushes to other branches run nothing. Each workflow cancels an older run
  of its ref, except on `develop`. The new `nightly.yml` runs `check.yml` and then `docs.yml` once a
  night when `develop` moved, so the site is built and published there, not on every pull request.
- `release.yml` has a group per tag that never cancels, so a release never stops half-way.
- The README shows the newest release in its Release row, by the
  [family's versioning rule](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/versioning.md).
- A docs site on GitHub Pages, `kataglyphis.github.io/AssetANT`: `docs.yml` calls the hub's `docs-pages.yml`
  with `builder: markdown`, which renders the README and every Markdown page in the family theme.
  The README links it and has its badge; `.docs-markdown/`, the local build, is ignored.
- `AGENTS.md` takes the family template's six sections, as the code repositories' do, and the hub's
  `agents-drift` gate is on; `quality-report.toml` names the README as the docs index. Its word census
  row rises from 172 to 334, the owner-directed exception for the template. `BACKLOG.md` joins the layout.
- Add `Colosseum-web` v2, v1's GLB with its meshes compressed by gltfpack 1.3 (`EXT_meshopt_compression`, positions
  and UVs as floats with 17-bit mantissas, 8-bit normals), and `scripts/meshopt/gltfpack_glb.py`, which builds
  gltfpack from meshoptimizer's source release, restores the copyright gltfpack drops and refuses an output whose
  images, materials, triangles, attributes, cameras, lights or active camera differ from its source; both inputs are
  pinned in hub data locks, and clean runs give the same archive.

- Add `Colosseum-ktx2`, `Colosseum-gltf` with its 69 textures as UASTC KTX2 (Zstandard, full mip chains) named by
  `KHR_texture_basisu` alone, release-only under CC BY 4.0 with a NOTICE of both conversions, and
  `scripts/ktx2/gltf_to_ktx2.py`, which converts a glTF archive with a KTX-Software build, both pinned in hub data
  locks; clean runs give the same archive.

- Add `kloofendal_43d_clear_puresky`, Greg Zaal's CC0 Poly Haven sky as six 512-pixel cube faces, release-only,
  for BeschleunigerBallett's skybox (which replaces its unlicensed DOOM2016 faces), and
  `scripts/cubemap/equirect_to_cubemap.py`, which converts an HDRI pinned by SHA-256 in `assets/<name>/cubemap.json`.

- Add `scripts/blender/export_gltf.py`, which bakes a Blender scene's box-projected and procedural
  materials into tiling textures and exports glTF 2.0, and with it two release-only conversions of
  `Colosseum` under CC BY 4.0 with a NOTICE of the changes: `Colosseum-gltf` (the full scene,
  117.3 MiB) and `Colosseum-web` (a lighter binary glTF for browsers, 17.5 MiB).

- Add `Colosseum`, a Blender scene of the Roman Colosseum with MaterialCraft textures (CC BY 4.0,
  Sulo456), as the first release-only asset: `source` may be `null`, `pack.sh` then packs
  `Resources/Models/<name>`, `fetch-source.sh` refuses it and `release.yml` only verifies its
  hand-published release.

- Establish JurassicPark's CC BY 4.0 provenance from matching source geometry and include the official license in a new, reproducible v2 archive.
- Share asset-spec lookup across fetch, pack and release, test its path and missing-file contract
  with a mutation, and make the shared duplication gate fatal with no exceptions.
- Add agent rules that require repository and ANTfrastructure reuse before writing Bash or
  PowerShell helpers and preserve the asset release contract.
- Reuse ANTfrastructure's Python interpreter probe in the image check and let the shared lint
  workflow grade every tracked shell script on every push and pull request.
- Search both script directories when ShellCheck follows the shared Renovate bootstrap companion.
- Keep the copied Renovate bootstrap within strict complexity and trailing-return limits in CI.
- Use the shared Windows Git selector when a WSL Renovate apply bootstraps the pinned hub;
  sync its exact copied helper alongside the bootstrap.
- Bootstrap a missing pinned ANTfrastructure checkout during a real Renovate apply and update
  direct submodules to their remote default tips; reports and previews do not clone.
- Add the shared Renovate configuration and one-command local dependency update wrapper.
- Add shared size, complexity, duplication and Ruff/ty reports in CI, plus a manual Python
  refactor preview. Generated local reports stay in ignored `logs/`.
