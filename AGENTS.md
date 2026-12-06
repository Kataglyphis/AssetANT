# AGENTS.md — AssetANT

Rules for agents and contributors, in the
[family template](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/repository-family.md).

Reuse first. Extend the hub's helper, script or CI step; do not add one
([the adoption rule](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/adopting-in-a-new-project.md#reuse-before-adding-functionality)).

## 1. What this project is

| Path | What lives there |
| --- | --- |
| `assets/<name>/asset.json` | One asset: source, licence, credit, archive SHA-256 |
| `scripts/` | `check.sh`, `pack.sh`, `fetch-source.sh`, `release-files.sh`; converters; `tests/` |
| `third_party/ANTfrastructure/` | The hub |

## 2. What ANTfrastructure owns — links only

| Topic | Where |
| --- | --- |
| Every topic, by owning page | [`INDEX.md`](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/INDEX.md) |
| Data repositories | [`data-repositories.md`](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/data-repositories.md) |

## 3. Critical invariant: submodule pins

Scripts are supported only at the recorded `third_party/ANTfrastructure` gitlink;
`git submodule update --init` restores it and `submodule-pins.yml` checks it.

## 4. Pitfalls specific to this project

`assets/<name>/asset.json` pins the source commit and the exact archive hash. Changing either needs
the pinned source fetched, the archive packed and the new bytes verified; Renovate cannot infer them.
The first 14 archives cannot be rebuilt from the rewritten source history, and a published release
is never replaced ([why](docs/assets.md#the-first-14-are-not-repacked)). With `prior-release.lock`,
reuse the hub's checksum-verified extractor and keep the old payload; pack tracked `licenses/` and
fail on destination conflicts.

## 5. Build, run, test

Prefer local runs: [how](https://github.com/Kataglyphis/ANTfrastructure/blob/develop/docs/consumer-image-contract.md#run-it-locally-first).

```bash
git submodule update --init
bash scripts/check.sh   # in the family image
bash third_party/ANTfrastructure/linux/scripts/run-lint-gates.sh "$(pwd)" --ratchets --agents-drift
```

| Workflow | What it runs |
| --- | --- |
| `check.yml`, `release.yml` | `check.sh`; a `<name>-v<N>` tag released |
| `lint-gates.yml`, `mutation-gates.yml`, `python-static.yml`, `python-refactor.yml` | Hub gates |
| `code-quality-report.yml`, `submodule-pins.yml`, `renovate-entrypoint.yml` | Hub reports |
| `docs.yml` | The site (hub `docs-pages.yml`) |

## 6. Docs owned by this repo

| Doc | Holds |
| --- | --- |
| `README.md`, `docs/assets.md` | The front page; everything else |
| `BACKLOG.md`, `CHANGELOG.md` | Open work; what changed |
| [The site](https://kataglyphis.github.io/AssetANT/) | Built from these |

A behaviour change updates these in the same commit.
