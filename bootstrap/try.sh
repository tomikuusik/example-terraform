#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
snap=$(cd "${1:?usage: bootstrap/try.sh <snapshot dir> [settings.yaml]}" && pwd)
settings=$(realpath "${2:-$repo/bootstrap/bootstrap.yaml}")
out=${OUT:-$(mktemp -d)}
mkdir -p "$out/.bootstrap/prod/raw" "$out/environments/prod"
cp -R "$snap/sonarqube" "$out/.bootstrap/prod/raw/"
[[ -d "$snap/github" ]] && cp -R "$snap/github" "$out/.bootstrap/prod/raw/"
cd "$out"

step() { uv run --quiet --project "$repo" sonar-iac-bootstrap "$@"; }
if [[ -d .bootstrap/prod/raw/github ]]; then
  step transform-properties --settings "$settings"
  step transform-match --settings "$settings"
fi
step generate-config --settings "$settings"
step generate-imports || echo "    (imports exit $?: see above)"

want=$(python3 -c 'import json; print(len(json.load(open(".bootstrap/prod/raw/sonarqube/projects.json"))))')
got=$(grep -l '^module "' data/projects/*/*.tf 2>/dev/null | wc -l)
echo "result: $out"
[[ "$got" -eq "$want" ]] || { echo "COUNT MISMATCH: $want projects in the snapshot, $got project files" >&2; exit 1; }
echo "counts ok: $want projects, $want files"
