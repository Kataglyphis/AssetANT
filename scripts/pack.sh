#!/usr/bin/env bash
# The archive hash must match asset.json unless --record refreshes its pin.
set -euo pipefail

usage() {
  printf 'usage: %s [--record] <BB Resources dir> <out dir> [name ...]\n' "$0" >&2
  exit 2
}

record=0
if [[ "${1:-}" == "--record" ]]; then
  record=1
  shift
fi
[[ $# -ge 2 ]] || usage
resources="$1"
out="$2"
shift 2

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=lib/asset-spec.sh
source "${root}/scripts/lib/asset-spec.sh"
[[ -d "${resources}" ]] || { printf 'no directory %s\n' "${resources}" >&2; exit 2; }
mkdir -p "${out}"
out="$(cd "${out}" && pwd)"

names=("$@")
if [[ ${#names[@]} -eq 0 ]]; then
  for spec in "${root}"/assets/*/asset.json; do
    names+=("$(basename "$(dirname "${spec}")")")
  done
fi

work="$(mktemp -d)"
trap 'rm -rf "${work}"' EXIT

# The archive carries this text, so the credit travels with the files; never the hash, which it would change.
write_attribution() {
  local spec="$1"
  local target="$2"
  jq -r '"\(.name): \(.summary)",
    "",
    "License:     \(.license)",
    "Attribution: \(.attribution)",
    "Origin:      \(.origin // "unknown")",
    (if (.notes // "") != "" then "Notes:       \(.notes)" else empty end),
    "",
    "Packed by AssetANT (https://github.com/Kataglyphis/AssetANT, assets/\(.name)/asset.json)",
    (if .source == null then "Release-only: this archive is the only copy of its files."
     else "from \(.source.repository) at \(.source.commit), \(.source.path)." end)' "${spec}" >"${target}"
  return 0
}

packed=()
for name in "${names[@]}"; do
  spec="$(asset_spec_require "${name}")" || exit $?
  # A release-only asset (source null) is packed from Resources/Models/<name>.
  path="$(jq -r --arg name "${name}" '.source.path // "Resources/Models/\($name)"' "${spec}")"
  file="$(jq -r '.file' "${spec}")"
  [[ "${path}" == Resources/* ]] || { printf '%s: source.path %s is not under Resources/\n' "${name}" "${path}" >&2; exit 1; }
  src="${resources}/${path#Resources/}"
  [[ -d "${src}" ]] || { printf '%s: no directory %s\n' "${name}" "${src}" >&2; exit 1; }
  [[ ! -e "${src}/ATTRIBUTION.txt" ]] || { printf '%s: %s/ATTRIBUTION.txt would be overwritten\n' "${name}" "${src}" >&2; exit 1; }

  # Two faces on one plane flicker with the draw order, so a scene that was taken apart has to stay so.
  if [[ -f "${root}/assets/${name}/coplanar.json" ]]; then
    python3 -I "${root}/scripts/coplanar/coplanar_faces.py" --asset "${root}/assets/${name}" "${src}" || {
      printf '%s: not packed, faces lie on each other or could not be measured (scripts/coplanar/coplanar_faces.py)\n' "${name}" >&2
      exit 1
    }
  fi

  stage="${work}/${name}"
  mkdir -p "${stage}"
  cp -R "${src}" "${stage}/${name}"
  license_dir="${root}/assets/${name}/licenses"
  if [[ -d "${license_dir}" ]]; then
    [[ ! -e "${stage}/${name}/LICENSES" ]] || { printf '%s: source already has LICENSES\n' "${name}" >&2; exit 1; }
    cp -R "${license_dir}" "${stage}/${name}/LICENSES"
  fi
  write_attribution "${spec}" "${stage}/${name}/ATTRIBUTION.txt"
  odd="$(find "${stage}" ! -type f ! -type d)"
  [[ -z "${odd}" ]] || { printf '%s: only files and directories are packed, not:\n%s\n' "${name}" "${odd}" >&2; exit 1; }

  # Sorted names, one owner, one mtime and normalised modes: the bytes depend on the content alone.
  LC_ALL=C tar --create --format=gnu --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner \
    --mode='u=rwX,go=rX' --no-acls --no-xattrs --no-selinux -C "${stage}" -f - "${name}" |
    xz -9 -T1 -c >"${out}/${file}.part"
  mv "${out}/${file}.part" "${out}/${file}"

  sha="$(sha256sum "${out}/${file}" | cut -d' ' -f1)"
  files="$(find "${stage}/${name}" -type f | wc -l)"
  bytes="$(find "${stage}/${name}" -type f -printf '%s\n' | awk '{ s += $1 } END { printf "%d", s }')"
  if [[ ${record} -eq 1 ]]; then
    jq --arg sha "${sha}" --argjson files "${files}" --argjson bytes "${bytes}" \
      '.sha256 = $sha | .unpacked = { files: $files, bytes: $bytes }' "${spec}" >"${spec}.part"
    mv "${spec}.part" "${spec}"
  fi
  recorded="$(jq -r '"\(.sha256) \(.unpacked.files) \(.unpacked.bytes)"' "${spec}")"
  if [[ "${recorded}" != "${sha} ${files} ${bytes}" ]]; then
    printf '%s: packed %s, asset.json records %s (sha256 files bytes; --record writes them)\n' \
      "${name}" "${sha} ${files} ${bytes}" "${recorded}" >&2
    exit 1
  fi
  rm -rf "${stage}"
  printf '%s  %s (%s files, %s bytes unpacked)\n' "${sha}" "${file}" "${files}" "${bytes}"
  packed+=("${file}")
done

(cd "${out}" && sha256sum "${packed[@]}" >SHA256SUMS)
