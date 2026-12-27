# AGENTS.md — AssetANT

Rules for agents and contributors. The
[family rules](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/AGENTS.md#rules-for-every-family-repository) apply too:
reuse the hub first, comment only the why, search with `rg`, open pull requests against `develop`.

## 1. What this project is

The family's 3D scenes and textures, kept out of the code. Each asset is a reproducible archive,
released as `<name>-v<N>`; consumers pin it by SHA-256 in a lock.

`assets/<name>/asset.json` holds one asset's source, licence, credit and archive SHA-256. `scripts/`
holds `check.sh`, `pack.sh`, `fetch-source.sh`, `release-files.sh`, the converters and `tests/`.
`third_party/ANTfrastructure/` is the hub.

## 2. What ANTfrastructure owns — links only

Which page owns a topic: [`INDEX.md`](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/INDEX.md). Data repositories,
consumers' locks and shared release finalization: [`data-repositories.md`](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/data-repositories.md#shared-release-finalization).

## 3. Critical invariant: submodule pins

The scripts source the hub at the recorded `third_party/ANTfrastructure` gitlink.
`git submodule update --init` restores it, and `submodule-pins.yml` checks it.

## 4. Pitfalls specific to this project

- Never replace a published release. A changed asset is a new version and a new tag.
- Release-only assets keep `source: null`. The producer downloads the complete existing release.
  An absent release follows [Release-only publication](docs/assets.md#release-only-publication).
  Never repair a draft or mismatch.
- Change `asset.json`'s source commit or archive hash only by fetching, packing with
  `pack.sh --record` and passing `check.sh`.
- The first 14 archives cannot be rebuilt ([why](docs/assets.md#the-first-14-are-not-repacked)). A
  corrected successor pins the old archive in `prior-release.lock`, and the hub's fetcher verifies it.
- A licence that was not found is `unknown`, never a guess.

## 5. Build, run, test

Run checks locally in the family image first
([how](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/consumer-image-contract.md#run-it-locally-first)).

| Task | Command | Runs in |
| --- | --- | --- |
| Check every asset (the push check) | `bash scripts/check.sh` | CI image |
| Pack and release an asset | [Releasing](docs/assets.md#releasing) | host |
| Lint gates | `bash third_party/ANTfrastructure/linux/scripts/run-lint-gates.sh .` | host |

Workflows: `check.yml` runs `check.sh` and `docs.yml` builds the site.
The hub's gates and reports: `lint-gates.yml`, `mutation-gates.yml`, `python-static.yml`,
`python-refactor.yml`, `code-quality-report.yml`, `submodule-pins.yml`, `renovate-entrypoint.yml`.
`codeql.yml` scans weekly. `release.yml` uploads an artifact on tags and manual dispatch.
Only its tag finalizer publishes releases through the hub.
Pull requests run the check and gates. `nightly.yml` runs the check and `docs.yml` when `develop` moved.
Only it publishes the site.

## 6. Docs owned by this repo

`README.md` is the front page. `docs/assets.md` owns asset and release rules.
`docs/converters.md` owns the converter guides. The [site](https://kataglyphis.github.io/AssetANT/)
is built from them. A behaviour change updates its owning doc in the same commit.
