<div align="center">
  <a href="https://jonasheinle.de">
    <img src="https://raw.githubusercontent.com/Kataglyphis/AssetANT/develop/images/logo.svg" alt="AssetANT logo: an ant in the Cornell box" width="200" />
  </a>

  <h1>AssetANT</h1>

  <h4>3D scenes and textures for the Kataglyphis projects, one reproducible archive per release, pinned by SHA-256.</h4>
</div>

<!-- readme-badges:start -->
<table align="center">
<tr><td align="right"><b>Build</b></td><td><a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/docs.yml"><img alt="Docs" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/docs.yml?branch=develop&amp;label=Docs&amp;style=flat-square"></a> <a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/check.yml"><img alt="Check" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/check.yml?branch=develop&amp;label=Check&amp;style=flat-square"></a></td></tr>
<tr><td align="right"><b>Release</b></td><td><a href="https://github.com/Kataglyphis/AssetANT/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/Kataglyphis/AssetANT?label=Latest%20release&amp;style=flat-square"></a> <a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/release.yml"><img alt="Release" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/release.yml?branch=develop&amp;label=Release&amp;style=flat-square"></a></td></tr>
<tr><td align="right"><b>Quality</b></td><td><a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/submodule-pins.yml"><img alt="Submodule pins" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/submodule-pins.yml?branch=develop&amp;label=Submodule%20pins&amp;style=flat-square"></a> <a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/code-quality-report.yml"><img alt="Code quality" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/code-quality-report.yml?branch=develop&amp;label=Code%20quality&amp;style=flat-square"></a> <a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/mutation-gates.yml"><img alt="Mutation gates" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/mutation-gates.yml?branch=develop&amp;label=Mutation%20gates&amp;style=flat-square"></a> <a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/python-static.yml"><img alt="Python static" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/python-static.yml?branch=develop&amp;label=Python%20static&amp;style=flat-square"></a> <a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/lint-gates.yml"><img alt="Quality gates" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/lint-gates.yml?branch=develop&amp;label=Quality%20gates&amp;style=flat-square"></a></td></tr>
<tr><td align="right"><b>Security</b></td><td><a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/codeql.yml"><img alt="CodeQL" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/codeql.yml?branch=develop&amp;label=CodeQL&amp;style=flat-square"></a> <a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/renovate-entrypoint.yml"><img alt="Renovate" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/renovate-entrypoint.yml?branch=develop&amp;label=Renovate&amp;style=flat-square"></a></td></tr>
<tr><td align="right"><b>Tools</b></td><td><a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/nightly.yml"><img alt="Nightly" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/nightly.yml?branch=develop&amp;label=Nightly&amp;style=flat-square"></a> <a href="https://github.com/Kataglyphis/AssetANT/actions/workflows/python-refactor.yml"><img alt="Refactor preview" src="https://img.shields.io/github/actions/workflow/status/Kataglyphis/AssetANT/python-refactor.yml?branch=develop&amp;label=Refactor%20preview&amp;style=flat-square"></a></td></tr>
<tr><td align="right"><b>Community</b></td><td><a href="https://github.com/Kataglyphis/AssetANT"><img alt="Top language" src="https://img.shields.io/github/languages/top/Kataglyphis/AssetANT?style=flat-square"></a> <a href="https://www.youtube.com/channel/UC3LZiH4sZzzaVBCUV8knYeg"><img alt="YouTube" src="https://img.shields.io/badge/YouTube-Kataglyphis-FF0000?logo=youtube&amp;logoColor=white&amp;style=flat-square"></a> <a href="https://twitter.com/Cataglyphis_"><img alt="X" src="https://img.shields.io/badge/X-@Cataglyphis__-000000?logo=x&amp;logoColor=white&amp;style=flat-square"></a> <a href="https://www.paypal.com/donate/?hosted_button_id=BX9AVVES2P9LN"><img alt="Donate" src="https://img.shields.io/badge/Donate-PayPal-00457C?logo=paypal&amp;logoColor=white&amp;style=flat-square"></a></td></tr>
</table>
<!-- readme-badges:end -->

[**Docs site**](https://kataglyphis.github.io/AssetANT/) · [Releases](https://github.com/Kataglyphis/AssetANT/releases)

The Kataglyphis family's 3D scenes, kept apart from the code that renders them. Git holds each
scene's metadata: its origin, license, credit and archive SHA-256. The files are a GitHub release
asset, one `<name>.tar.xz` per release. A consumer pins each archive in a lock file and fetches it
at build time. [BeschleunigerBallett](https://github.com/Kataglyphis/BeschleunigerBallett) is the
first, and these releases are the only copy of its old scenes
([why](docs/assets.md#the-first-14-are-not-repacked)). [ModelANT](https://github.com/Kataglyphis/ModelANT)
does the same for the family's machine-learning models.

## Highlights

- **One release per asset version**, tag `<name>-v<N>`: one changed asset moves one lock line.
- **Reproducible archives**: sorted entries, mtime 0, owner 0, `xz -9` on one thread ([details](docs/assets.md#an-archive)).
- **Never replaced**: a changed asset is a new version, and `release.yml` checks a published release.
- **The credit travels with the files**: every archive carries `ATTRIBUTION.txt`, written from its `asset.json`.
- **No license is guessed**: what was not found is `unknown`. `notes` says how each one was established.
- **Checked on every push**: `scripts/check.sh` validates every `asset.json`; the hub's lint gates check the scripts.

## Quick start

```bash
git clone --branch develop https://github.com/Kataglyphis/AssetANT.git
cd AssetANT
git submodule update --init third_party/ANTfrastructure
# Every asset.json is complete and docs/assets.md lists it, on the family image's pinned CPython.
docker run --rm -v "$PWD:/workspace" -w /workspace \
  ghcr.io/kataglyphis/kataglyphis_beschleuniger:latest bash scripts/check.sh
```

A consumer does not clone this: it pins each archive in a lock, as
[docs/assets.md](docs/assets.md#using-an-asset) shows.

## Documentation

| Topic | Read |
| --- | --- |
| The assets, their licences, sizes and releases | [docs/assets.md](docs/assets.md#the-assets) |
| What each file here does | [docs/assets.md](docs/assets.md#layout) |
| What an archive holds, and why its bytes are reproducible | [docs/assets.md](docs/assets.md#an-archive) |
| Releasing, adding or changing an asset | [docs/assets.md](docs/assets.md#releasing) |
| Using an asset in a consumer | [docs/assets.md](docs/assets.md#using-an-asset) |
| Why scenes live outside the code | [`data-repositories.md`](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/data-repositories.md) |
| Rules for agents and contributors | [AGENTS.md](AGENTS.md) |
| Known work; changes | [BACKLOG.md](BACKLOG.md), [CHANGELOG.md](CHANGELOG.md) |
| This README and docs/ as a site | [kataglyphis.github.io/AssetANT](https://kataglyphis.github.io/AssetANT/) |

## Contributing and contact

AssetANT is one of the
[Kataglyphis repositories](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/repository-family.md),
which share one way to contribute and one contact. Licence: the scripts and metadata are MIT,
see [LICENSE](LICENSE). Every asset is under its own license: see [the assets](docs/assets.md#the-assets), its
`asset.json` and its archive's `ATTRIBUTION.txt`.
