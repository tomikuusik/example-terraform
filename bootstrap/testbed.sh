#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

H=http://localhost:9110
A=(-s -u admin:admin)
TESTBED=../sonarqube-iac-testbed
LOCAL=.mise.local.toml

curl "${A[@]}" -f "$H/api/system/status" | jq -e '.status == "UP"' >/dev/null || { echo "testbed not UP at $H" >&2; exit 1; }

# create / add_user fail harmlessly when they already exist.
curl "${A[@]}" -o /dev/null -X POST "$H/api/user_groups/create" -d name=iac-bootstrap
curl "${A[@]}" -o /dev/null -X POST "$H/api/user_groups/add_user" -d name=iac-bootstrap -d login=admin
echo "granting Browse on every private project (~2 min) ..."
for p in $(seq 1 20); do
  keys=$(curl "${A[@]}" "$H/api/projects/search?ps=500&p=$p&visibility=private&qualifiers=TRK" | jq -r '.components[].key')
  [[ -n "$keys" ]] || break
  echo "$keys"
done | xargs -P 8 -I{} curl "${A[@]}" -o /dev/null -X POST "$H/api/permissions/add_group" \
  -d groupName=iac-bootstrap -d permission=user --data-urlencode projectKey={}

mkdir -p .bootstrap/main/raw/github
sed 's/^ignore_groups: \[Anyone\]$/ignore_groups: [Anyone, iac-bootstrap]/' bootstrap/bootstrap.yaml > .bootstrap/settings.yaml
grep -q '^ignore_groups: \[Anyone, iac-bootstrap\]$' .bootstrap/settings.yaml || { echo "ignore_groups not set in .bootstrap/settings.yaml" >&2; exit 1; }
cp "$TESTBED"/seed/out/github/*.json .bootstrap/main/raw/github/

token=$(curl "${A[@]}" -X POST "$H/api/user_tokens/generate" -d "name=iac-$(date +%s)" | jq -er .token)
[[ -f $LOCAL ]] || cp .mise.local.toml.example "$LOCAL"
chmod 600 "$LOCAL"
sed -i -e "s|^SONAR_HOST = .*|SONAR_HOST = \"$H\"|" -e "s|^SONAR_TOKEN = .*|SONAR_TOKEN = \"$token\"|" "$LOCAL"
grep -q '^SETTINGS = ' "$LOCAL" || sed -i 's|^\[env\]$|[env]\nSETTINGS = ".bootstrap/settings.yaml"   # bootstrap/testbed.sh|' "$LOCAL"
mise trust -q .

cat <<EOF
Connected to $H. Next, as in the standard case (bootstrap/README.md), except that GitHub is not fetched:
  NO_GITHUB=1 mise run bootstrap -- fetch
  mise run bootstrap -- transform
  FORCE=1 mise run bootstrap -- generate
EOF
