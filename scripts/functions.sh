# Sourced first by every script: strict mode, the repository root as working folder, shared functions.
# A script ends in exec where it can, so that Ctrl-C or a cancelled CI run reaches the program, which then releases the state lock.
set -o nounset -o errexit -o pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
export TF_IN_AUTOMATION=1 TF_INPUT=0

die() {
  echo "$(basename "$0"): $*" >&2
  exit 2
}

# Prints the root module of the environment that is the script's first argument.
environment_dir() {
  local environment=${1:-}
  [[ -f environments/$environment/main.tf ]] || die "usage: $(basename "$0") <environment> [<option>...]: '$environment' is not a folder of environments/"
  [[ ${MISE_ENV:-$environment} == "$environment" ]] || die "$environment, but MISE_ENV=$MISE_ENV: the secrets of one environment would reach another"
  echo "environments/$environment"
}

require_token() {
  [[ -n ${SONAR_TOKEN:-} ]] || die "SONAR_TOKEN is not set: README.md, Environment variables"
}
