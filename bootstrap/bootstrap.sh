#!/usr/bin/env bash
# Bootstrap this repository from an existing SonarQube (+ GitHub custom properties).
# STRICTLY READ-ONLY: SonarQube and GitHub are only read (GET), OpenTofu is never run.
# The scripts write local files only (.bootstrap/, data/, the issue form,
# environments/base.tfvars.json + imports.tf). Plans and applies are yours.
#
#   bootstrap/bootstrap.sh all         # fetch + transform + generate, then prints the manual steps
#   bootstrap/bootstrap.sh <step>      # one step: fetch transform generate
#
# generate writes the import blocks too - from the data files + raw SonarQube data, no plan
# needed. Review your plan as a spreadsheet afterwards: mise run plan:csv.
# Connection data comes from the environment - define it in .mise.local.toml
# (see .mise.local.toml.example) and run this through `mise run bootstrap -- <step>`.
#
# Settings (environment variables):
#   SETTINGS     bootstrap settings (default: bootstrap/bootstrap.yaml)
#   ONBOARD=...  what `generate` adds: team folders and project keys, or none (the platform only); default: all
#   FORCE=1      let `generate` overwrite existing data files (it never deletes any)
#   NO_GITHUB=1  skip the GitHub fetch + match (no sof_code / service_id)
set -euo pipefail
cd "$(dirname "$0")/.."

SETTINGS="${SETTINGS:-bootstrap/bootstrap.yaml}"
ROOT=environments/main

py() { echo "==> bootstrap.$1" >&2; uv run python -m "bootstrap.$1" "${@:2}"; }
manual_plan() {
  cat <<EOF

Next, by hand (the tools never run OpenTofu):
  cd $ROOT
  mise exec -- tofu init
  mise exec -- tofu plan -out=plan.tfplan
  mise exec -- tofu show -json plan.tfplan > plan.json
  cd ../.. && mise run plan:csv
EOF
}

fetch() {
  py fetch.sonarqube
  [[ -n "${NO_GITHUB:-}" ]] || py fetch.github --settings "$SETTINGS"
}

transform() {
  [[ -n "${NO_GITHUB:-}" ]] && { echo "NO_GITHUB set - skipping the GitHub match"; return; }
  py transform.github_properties --settings "$SETTINGS"
  py transform.match_projects --settings "$SETTINGS"
}

generate() {
  py generate.config --settings "$SETTINGS" ${FORCE:+--force} ${ONBOARD+--onboard "$ONBOARD"}
  echo "==> tools.issue_form" >&2; uv run python -m tools.issue_form >/dev/null
  py generate.imports
  py generate.cleanup --settings "$SETTINGS"
}

case "${1:-}" in
  fetch | transform | generate) "$1" ;;
  all) fetch; transform; generate; manual_plan ;;
  *) sed -n '2,19p' "$0" >&2; exit 2 ;;
esac
