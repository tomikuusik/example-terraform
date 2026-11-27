# shellcheck shell=bash
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)

environment_dir() {
  [[ $# -eq 1 ]] || { echo "usage: bin/$(basename "$0") <env>" >&2; exit 2; }
  local dir=$root/environments/$1
  [[ $1 =~ ^[A-Za-z0-9_-]+$ && -f $dir/terraform.tf ]] || { echo "not an environment: environments/$1" >&2; exit 2; }
  echo "$dir"
}

decrypt_secrets() {
  [[ ! -f $1/secrets.enc.json ]] || sops decrypt --output "$1/secrets.auto.tfvars.json" "$1/secrets.enc.json"
}
