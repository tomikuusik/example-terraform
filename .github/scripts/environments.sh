#!/usr/bin/env bash
# .github/scripts/environments.sh [ENV]: `list=<JSON list>` for a GitHub Actions matrix - every environment CI
# applies (environments/<env>/ with a terraform.tf, not `example`), or only ENV, which must be one of them.
set -o nounset -o errexit -o pipefail
cd "$(dirname "$0")/../.."
[[ $# -le 1 ]] || { echo "usage: $0 [ENV]" >&2; exit 2; }

all=$(for f in environments/*/terraform.tf; do basename "$(dirname "$f")"; done | grep -vx example || true)
if [[ -n ${1:-} ]]; then
  grep -qxF -- "$1" <<<"$all" || { echo "::error::not an environment: $1 - one of: $(paste -sd ' ' <<<"$all")" >&2; exit 1; }
  all=$1
fi
[[ -n $all ]] || { echo "::error::no environment to run" >&2; exit 1; }
echo "list=$(jq -Rsc 'split("\n") | map(select(. != ""))' <<<"$all")"
