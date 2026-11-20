#!/usr/bin/env bash
# Offline dry run of the whole bootstrap on a raw snapshot folder, in a temp dir (never in this repo):
# transform (if github/ is there) -> generate -> schemas -> imports. Checks that every project of the
# snapshot gets exactly one file. No SonarQube, no GitHub, no OpenTofu.
#
#   mise run bootstrap:try -- <snapshot dir: sonarqube/ [+ github/]> [settings.yaml]
#
# Settings default to bootstrap/bootstrap.yaml. OUT=<dir> keeps the result there (default: a new temp dir).
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
snap=$(cd "${1:?usage: bootstrap/try.sh <snapshot dir> [settings.yaml]}" && pwd)
settings=$(realpath "${2:-$repo/bootstrap/bootstrap.yaml}")
out=${OUT:-$(mktemp -d)}
mkdir -p "$out/.bootstrap/raw"
cp -r "$snap/sonarqube" "$out/.bootstrap/raw/"
[[ -d "$snap/github" ]] && cp -r "$snap/github" "$out/.bootstrap/raw/"
cd "$out"

py() { echo "==> $1" >&2; PYTHONPATH="$repo" uv run --quiet --project "$repo" python -m "$@"; }
if [[ -d .bootstrap/raw/github ]]; then
  py bootstrap.transform.github_properties --settings "$settings"
  py bootstrap.transform.match_projects --settings "$settings"
fi
py bootstrap.generate.config --settings "$settings"
py tools.schemas >/dev/null
py bootstrap.generate.imports || echo "    (imports exit $?: conflicts listed above)"

want=$(python3 -c 'import json; print(len(json.load(open(".bootstrap/raw/sonarqube/projects.json"))))')
got=$(find projects -name '*.yaml' | wc -l)
echo "result: $out"
[[ "$got" -eq "$want" ]] || { echo "COUNT MISMATCH: $want projects in the snapshot, $got project files" >&2; exit 1; }
echo "counts ok: $want projects, $want files"
