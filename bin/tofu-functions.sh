# shellcheck shell=bash
# Shared by bin/tofu-*: argument and environment checks, secrets, init. Sourced, never run.
# Every check names what is missing and never prints a value.
set -o nounset -o errexit -o pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export TF_IN_AUTOMATION=1

die() {
  echo "$(basename "$0"): $*" >&2
  exit 2
}

# The environments: every environments/<env>/ with a terraform.tf.
environments() {
  local f
  for f in "$root"/environments/*/terraform.tf; do basename "$(dirname "$f")"; done
}

# environment_dir "$@": the root module of the one argument, or exit 2.
environment_dir() {
  local list
  list=$(environments | paste -sd ' ')
  [[ $# -eq 1 ]] || die "usage: bin/$(basename "$0") <env> - one of: $list"
  local dir=$root/environments/$1
  [[ $1 =~ ^[A-Za-z0-9_-]+$ && -f $dir/terraform.tf ]] || die "not an environment: environments/$1 - one of: $list"
  echo "$dir"
}

# environment_connection <env>: use the environment's own connection when the caller has one. SONAR_TOKEN_<ENV> and
# SONAR_HOST_<ENV> (the name in upper case, - as _) replace SONAR_TOKEN and SONAR_HOST, so one .mise.local.toml
# holds every instance. In CI the GitHub Environment sets the plain variables.
environment_connection() {
  local suffix=${1^^} name
  suffix=${suffix//-/_}
  for name in SONAR_TOKEN SONAR_HOST; do
    local own=${name}_$suffix
    [[ -z ${!own:-} ]] || export "$name=${!own}"
  done
}

# The remote backend's host in the environment's terraform.tf; empty without one.
backend_host() {
  sed -n 's/^[[:space:]]*hostname[[:space:]]*=[[:space:]]*"\([^"]*\)".*/\1/p' "$1/terraform.tf" | head -1
}

# The variable OpenTofu reads the backend's token from (TF_TOKEN_<host>, '-' -> '__', '.' -> '_'); empty
# without a remote backend, or when `tofu login` stored the token in the CLI credentials file.
backend_token_var() {
  local host
  host=$(backend_host "$1")
  [[ -n $host ]] || return 0
  jq -e --arg h "$host" '.credentials[$h].token' "${HOME:-/nonexistent}/.terraform.d/credentials.tfrc.json" >/dev/null 2>&1 && return 0
  host=${host//-/__}
  echo "TF_TOKEN_${host//./_}"
}

# Exit 2 listing every variable in "$@" that is unset or empty.
require_env() {
  local name missing=()
  for name in "$@"; do [[ -n ${!name:-} ]] || missing+=("$name"); done
  [[ ${#missing[@]} -eq 0 ]] || die "environment variables not set: ${missing[*]} (.mise.local.toml locally, the GitHub environment's secrets in CI)"
}

# What every OpenTofu call against the environment in $1 needs: the SonarQube token and the backend's.
require_connection() {
  local token
  token=$(backend_token_var "$1")
  # shellcheck disable=SC2086 # empty: no backend token needed
  require_env SONAR_TOKEN $token
}

# Decrypt environments/<env>/secrets.enc.json to the git-ignored secrets.auto.tfvars.json, if there is one.
decrypt_secrets() {
  [[ -f $1/secrets.enc.json ]] || return 0
  [[ -n ${SOPS_AGE_KEY:-} || -n ${SOPS_AGE_KEY_FILE:-} || -f ${XDG_CONFIG_HOME:-${HOME:-/nonexistent}/.config}/sops/age/keys.txt ]] \
    || die "$1/secrets.enc.json needs an age key: SOPS_AGE_KEY or SOPS_AGE_KEY_FILE"
  sops decrypt --output "$1/secrets.auto.tfvars.json" "$1/secrets.enc.json"
}

# JSON file $1, or {} when it does not exist.
json_or_empty() {
  if [[ -f $1 ]]; then cat "$1"; else echo '{}'; fi
}

# The value OpenTofu uses for variable $2 of the environment in $1: secrets.auto.tfvars.json wins over TF_VAR_$2.
secret_value() {
  local file=$1/secrets.auto.tfvars.json env=TF_VAR_$2
  if [[ -f $file ]] && jq -e --arg v "$2" 'has($v)' "$file" >/dev/null; then
    jq -c --arg v "$2" '.[$v]' "$file"
  else
    printf '%s' "${!env:-"{}"}"
  fi
}

# Exit 2 unless the secrets cover the platform data (environments/base.tfvars.json with the environment's own
# terraform.auto.tfvars.json over it, as base.tf merges them): a value for every key in secured_setting_keys,
# client_secret and private_key for every managed alm key.
require_secrets() {
  local base own secured alm problems
  base=$(json_or_empty "$root/environments/base.tfvars.json")
  own=$(json_or_empty "$1/terraform.auto.tfvars.json")
  secured=$(secret_value "$1" secured_settings)
  alm=$(secret_value "$1" alm_secrets)
  jq -e 'type == "object"' <<<"$secured" >/dev/null 2>&1 || die "secured_settings is not a JSON object (TF_VAR_secured_settings or secrets.enc.json)"
  jq -e 'type == "object"' <<<"$alm" >/dev/null 2>&1 || die "alm_secrets is not a JSON object (TF_VAR_alm_secrets or secrets.enc.json)"
  problems=$(jq -nr --argjson b "$base" --argjson e "$own" --argjson s "$secured" --argjson a "$alm" '
    ($e.secured_setting_keys // $b.secured_setting_keys // []) as $keys
    | ((($b.alm // {}) + ($e.alm // {})) | with_entries(select(.value != null and .value.managed != false)) | keys) as $managed
    | ($keys - ($s | keys) | map("secured_settings[\"\(.)\"]"))
      + [$managed[] as $k | ("client_secret", "private_key") as $f | select(($a[$k][$f] // "") == "") | "alm_secrets[\"\($k)\"].\($f)"]
    | .[]')
  [[ -z $problems ]] || die "secrets missing (TF_VAR_secured_settings, TF_VAR_alm_secrets or secrets.enc.json): $(paste -sd ' ' <<<"$problems")"
}

# tofu init against the environment's backend.
tofu_init() {
  tofu -chdir="$1" init -input=false -no-color
}
