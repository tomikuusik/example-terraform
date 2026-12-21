#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

H=http://localhost:9110
A=(-s -u admin:admin)
LOCAL=.mise.local.toml

curl "${A[@]}" -f "$H/api/system/status" | jq -e '.status == "UP"' >/dev/null || { echo "testbed not UP at $H" >&2; exit 1; }

curl "${A[@]}" -o /dev/null -X POST "$H/api/user_groups/create" -d name=iac-bootstrap
curl "${A[@]}" -o /dev/null -X POST "$H/api/user_groups/add_user" -d name=iac-bootstrap -d login=admin
echo "granting Browse on every private project (~2 min) ..."
for p in $(seq 1 20); do
  keys=$(curl "${A[@]}" "$H/api/projects/search?ps=500&p=$p&visibility=private&qualifiers=TRK" | jq -r '.components[].key')
  [[ -n "$keys" ]] || break
  echo "$keys"
done | xargs -P 8 -I{} curl "${A[@]}" -o /dev/null -X POST "$H/api/permissions/add_group" \
  -d groupName=iac-bootstrap -d permission=user --data-urlencode projectKey={}

token=$(curl "${A[@]}" -X POST "$H/api/user_tokens/generate" -d "name=iac-$(date +%s)" | jq -er .token)
[[ -f $LOCAL ]] || cp .mise.local.toml.example "$LOCAL"
chmod 600 "$LOCAL"
sed -i -e "s|^SONAR_HOST = .*|SONAR_HOST = \"$H\"|" -e "s|^SONAR_TOKEN = .*|SONAR_TOKEN = \"$token\"|" \
  -e "s|^TF_VAR_secured_setting_values = .*|TF_VAR_secured_setting_values = '{\"sonar.auth.github.clientSecret.secured\": \"fake-for-the-testbed\"}'|" "$LOCAL"
grep -q '^TF_VAR_secured_setting_values = ' "$LOCAL" || echo "add TF_VAR_secured_setting_values to $LOCAL: see .mise.local.toml.example" >&2
mise trust -q .

echo "Connected to $H. Next: mise run bootstrap -- all --env test --team unassigned"
