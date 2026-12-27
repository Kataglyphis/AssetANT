#!/usr/bin/env bash
# Release payloads must preserve the archive hash pinned by asset.json.
set -euo pipefail

[[ $# -eq 3 ]] || { printf 'usage: %s <BB Resources dir> <name> <out dir>\n' "$0" >&2; exit 2; }
resources="$1"
name="$2"
out="$3"

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=lib/asset-spec.sh
source "${root}/scripts/lib/asset-spec.sh"
spec="$(asset_spec_require "${name}")" || exit $?
tag="${name}-v$(jq -r '.version' "${spec}")"
file="$(jq -r '.file' "${spec}")"
dir="${out}/${tag}"

rm -rf "${dir}"
mkdir -p "${dir}"
bash "${root}/scripts/pack.sh" "${resources}" "${dir}" "${name}"
cp "${spec}" "${dir}/${name}.asset.json"
(cd "${dir}" && sha256sum "${file}" "${name}.asset.json" >SHA256SUMS)

printf '%s: complete flat payload in %s\n' "${tag}" "${dir}"
