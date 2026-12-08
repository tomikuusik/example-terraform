#!/usr/bin/env bash
# .github/scripts/in-image.sh <command...>: run a command in the image `ci.yaml` built with buildah, with the
# repository at /repo. Only the variables below enter the container, passed by name: a value never appears in
# a command line. The bin/tofu-* scripts check inside that each one they need is set.
set -o nounset -o errexit -o pipefail
[[ $# -gt 0 ]] || { echo "usage: $0 <command...>" >&2; exit 2; }

vars=(CI SONAR_TOKEN TF_VAR_secured_settings TF_VAR_alm_secrets SOPS_AGE_KEY)
# the backend's token, TF_TOKEN_<host>, and any other the environments use
mapfile -t tokens < <(compgen -e | grep '^TF_TOKEN_' || true)

args=()
for v in "${vars[@]}" "${tokens[@]}"; do args+=(--env "$v"); done
exec podman run --rm --volume "$PWD:/repo:Z" "${args[@]}" "${IMAGE:-localhost/sonarqube-iac}" "$@"
