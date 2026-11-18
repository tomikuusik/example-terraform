#!/usr/bin/env bash
# Bootstrap this repository from an existing SonarQube (+ GitHub custom properties).
# STRICTLY READ-ONLY: SonarQube and GitHub are only read (GET), OpenTofu is never run.
# The scripts write local files only (.bootstrap/, config/, projects/, schemas/,
# environments/main/*.tf.json / imports.tf). Plans and applies are yours.
#
#   tools/bootstrap.sh all         # fetch + transform + generate, then prints the manual steps
#   tools/bootstrap.sh <step>      # one step: fetch transform generate imports
#
# `imports` reads the plan JSON you produced yourself (PLAN, default environments/main/plan.json).
# Connection data comes from the environment - define it in .mise.local.toml
# (see .mise.local.toml.example) and run this through `mise run bootstrap -- <step>`.
#
# Settings (environment variables):
#   SETTINGS     bootstrap settings (default: bootstrap.yaml)
#   PLAN         plan JSON for `imports` (default: environments/main/plan.json)
#   FORCE=1      let `generate` overwrite existing data files (it never deletes any)
#   NO_GITHUB=1  skip the GitHub fetch + match (no sof_code / service_id)
set -euo pipefail
cd "$(dirname "$0")/.."

SETTINGS="${SETTINGS:-bootstrap.yaml}"
ROOT=environments/main
PLAN="${PLAN:-$ROOT/plan.json}"

py() { echo "==> tools.$1" >&2; uv run python -m "tools.$1" "${@:2}"; }  # progress: one header per tool
need_env() {  # fail early with a hint instead of deep inside the API client
  local missing=()
  for v in SONAR_HOST SONAR_TOKEN; do [[ -n "${!v:-}" ]] || missing+=("$v"); done
  (( ${#missing[@]} == 0 )) || { echo "not set: ${missing[*]} - define them in .mise.local.toml (see .mise.local.toml.example) and run via mise" >&2; exit 2; }
}
manual_plan() {  # what to run yourself - printed, never executed
  cat <<EOF

Next, by hand (the tools never run OpenTofu):
  cd $ROOT
  mise exec -- tofu init
  mise exec -- tofu plan -out=plan.tfplan
  mise exec -- tofu show -json plan.tfplan > plan.json
EOF
}

fetch() {  # raw data only (GET requests)
  need_env
  py fetch.sonarqube
  [[ -n "${NO_GITHUB:-}" ]] || py fetch.github --settings "$SETTINGS"
}

transform() {  # raw -> derived
  [[ -n "${NO_GITHUB:-}" ]] && { echo "NO_GITHUB set - skipping the GitHub match"; return; }
  py transform.github_properties --settings "$SETTINGS"
  py transform.match_projects --settings "$SETTINGS"
}

generate() {  # raw + derived -> config/, projects/, schemas/
  py generate.config --settings "$SETTINGS" ${FORCE:+--force}
  py generate.schemas >/dev/null
}

imports() {  # your plan JSON + raw data -> environments/main/imports.tf
  [[ -f "$PLAN" ]] || { echo "no plan JSON at $PLAN - create it first:" >&2; manual_plan >&2; exit 2; }
  py generate.imports --plan "$PLAN"
  echo; echo "Plan again (same commands) - what is left are the real differences:"; manual_plan
}

case "${1:-}" in
  fetch | transform | generate | imports) "$1" ;;
  all) fetch; transform; generate; manual_plan; echo "  then: mise run bootstrap -- imports" ;;
  *) sed -n '2,18p' "$0" >&2; exit 2 ;;
esac
