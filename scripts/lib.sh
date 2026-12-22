# Sourced first by every script of this folder: strict mode, the repository root as working folder, shared functions.
# A script ends in exec where it can, so that Ctrl-C or a cancelled CI run reaches the program, which then releases the state lock.
set -o nounset -o errexit -o pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
export TF_IN_AUTOMATION=1 TF_INPUT=0

die() {
  echo "scripts/$(basename "$0"): $*" >&2
  exit 2
}

# Prints the root module of the environment that is the script's only argument.
environment_dir() {
  [[ $# -eq 1 && -f environments/$1/main.tf ]] || die "usage: scripts/$(basename "$0") <environment>, a folder of environments/"
  [[ ${MISE_ENV:-$1} == "$1" ]] || die "$1, but MISE_ENV=$MISE_ENV: the secrets of one environment would reach another"
  echo "environments/$1"
}
