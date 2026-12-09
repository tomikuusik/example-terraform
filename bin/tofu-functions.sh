set -o nounset -o errexit -o pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export TF_IN_AUTOMATION=1

die() {
  echo "$(basename "$0"): $*" >&2
  exit 2
}

environments() {
  local f
  for f in "$root"/environments/*/terraform.tf; do basename "$(dirname "$f")"; done
}

ci_environments() {
  environments | grep -vxE 'example' || true
}

environment_dir() {
  local list
  list=$(environments | paste -sd ' ')
  [[ $# -eq 1 ]] || die "usage: bin/$(basename "$0") <env> - one of: $list"
  local dir=$root/environments/$1
  [[ $1 =~ ^[A-Za-z0-9_-]+$ && -f $dir/terraform.tf ]] || die "not an environment: environments/$1 - one of: $list"
  echo "$dir"
}

environment_connection() {
  local suffix=${1^^} name
  suffix=${suffix//-/_}
  for name in SONAR_TOKEN SONAR_HOST; do
    local own=${name}_$suffix
    [[ -z ${!own:-} ]] || export "$name=${!own}"
  done
}

backend_host() {
  sed -n 's/^[[:space:]]*hostname[[:space:]]*=[[:space:]]*"\([^"]*\)".*/\1/p' "$1/terraform.tf" | head -1
}

backend_token_var() {
  local host
  host=$(backend_host "$1")
  [[ -n $host ]] || return 0
  jq -e --arg h "$host" '.credentials[$h].token' "${HOME:-/nonexistent}/.terraform.d/credentials.tfrc.json" >/dev/null 2>&1 && return 0
  host=${host//-/__}
  echo "TF_TOKEN_${host//./_}"
}

require_env() {
  local name missing=()
  for name in "$@"; do [[ -n ${!name:-} ]] || missing+=("$name"); done
  [[ ${#missing[@]} -eq 0 ]] || die "environment variables not set: ${missing[*]} (.mise.local.toml locally, the GitHub environment's secrets in CI)"
}

require_connection() {
  local token
  token=$(backend_token_var "$1")
  require_env SONAR_TOKEN ${token:+"$token"}
}

decrypt_secrets() {
  [[ -f $1/secrets.enc.json ]] || return 0
  [[ -n ${SOPS_AGE_KEY:-} || -n ${SOPS_AGE_KEY_FILE:-} || -f ${XDG_CONFIG_HOME:-${HOME:-/nonexistent}/.config}/sops/age/keys.txt ]] \
    || die "$1/secrets.enc.json needs an age key: SOPS_AGE_KEY or SOPS_AGE_KEY_FILE"
  secrets_file=$1/secrets.auto.tfvars.json
  sops decrypt --output "$1/secrets.auto.tfvars.json" "$1/secrets.enc.json"
}

json_or_empty() {
  if [[ -f $1 ]]; then cat "$1"; else echo '{}'; fi
}

secret_value() {
  local file=$1/secrets.auto.tfvars.json env=TF_VAR_$2
  if [[ -f $file ]] && jq -e --arg v "$2" 'has($v)' "$file" >/dev/null; then
    jq -c --arg v "$2" '.[$v]' "$file"
  else
    printf '%s' "${!env:-"{}"}"
  fi
}

require_secrets() {
  local base own secured alm problems
  base=$(json_or_empty "$root/environments/base.tfvars.json")
  own=$(json_or_empty "$1/terraform.auto.tfvars.json")
  secured=$(secret_value "$1" secured_settings)
  alm=$(secret_value "$1" alm_secrets)
  jq -e 'type == "object"' <<<"$secured" >/dev/null 2>&1 || die "secured_settings is not a JSON object (TF_VAR_secured_settings or secrets.enc.json)"
  jq -e 'type == "object"' <<<"$alm" >/dev/null 2>&1 || die "alm_secrets is not a JSON object (TF_VAR_alm_secrets or secrets.enc.json)"
  problems=$(jq -nr --argjson b "$base" --argjson e "$own" --slurpfile s <(printf '%s' "$secured") --slurpfile a <(printf '%s' "$alm") '
    $s[0] as $s | $a[0] as $a
    | ($e.secured_setting_keys // $b.secured_setting_keys // []) as $keys
    | ((($b.alm // {}) + ($e.alm // {})) | with_entries(select(.value != null and .value.managed != false)) | keys) as $managed
    | ($keys - ($s | keys) | map("secured_settings[\"\(.)\"]"))
      + [$managed[] as $k | ("client_secret", "private_key") as $f | select(($a[$k][$f] // "") == "") | "alm_secrets[\"\($k)\"].\($f)"]
    | .[]')
  [[ -z $problems ]] || die "secrets missing (TF_VAR_secured_settings, TF_VAR_alm_secrets or secrets.enc.json): $(paste -sd ' ' <<<"$problems")"
}

remove_decrypted_secrets() {
  [[ -z ${secrets_file:-} ]] || rm -f "$secrets_file"
}

tofu_init() {
  tofu -chdir="$1" init -input=false -no-color
}

sonar_get() {
  printf 'user = "%s:"\n' "$SONAR_TOKEN" | curl -sSf --retry 3 --get --config - "${SONAR_HOST%/}/api/$1" "${@:2}"
}

sonar_project_pages() {
  local p=1
  while :; do
    sonar_get projects/search -d qualifiers=TRK -d ps=500 -d "p=$p" >"$1/p$p.json" || return 1
    [[ $(jq '.components | length' "$1/p$p.json") -eq 500 ]] || return 0
    p=$((p + 1))
  done
}
