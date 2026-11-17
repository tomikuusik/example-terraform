#!/usr/bin/env bash
# Print the resolved (fully merged) config of one project, as the factory sees it.
#   tools/show_project.sh PAY:billing        (or: mise run show -- PAY:billing)
# Config: environment root to evaluate in (override with ENV_DIR=...).
set -euo pipefail
ENV_DIR="${ENV_DIR:-environments/demo}"

if [[ $# -ne 1 || "$1" == -h || "$1" == --help ]]; then
  echo "usage: $0 <PROJECT_KEY>   e.g. $0 PAY:billing" >&2
  exit 2
fi
key="$1"
# The key ends up inside an HCL expression - allow only valid project key characters.
[[ "$key" =~ ^[A-Za-z0-9:._-]+$ ]] || { echo "invalid project key: $key" >&2; exit 2; }

tofu -chdir="$ENV_DIR" init -input=false >/dev/null
echo "{ resolved = module.project_factory.resolved[\"$key\"], permissions = module.project_factory.group_permissions[\"$key\"] }" \
  | tofu -chdir="$ENV_DIR" console -var-file=demo.tfvars
