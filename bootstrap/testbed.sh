#!/usr/bin/env bash
# experiment only: connect this checkout to ../sonarqube-iac-testbed, then bootstrap as usual.
# Writes to the testbed instance (a token, group iac-bootstrap with Browse on every private
# project) and locally: .mise.local.toml (SONAR_HOST, SONAR_TOKEN, SETTINGS; other values kept),
# .bootstrap/settings.yaml (ignores iac-bootstrap), .bootstrap/raw/github/ (the fake GitHub files).
# Re-runnable. Needs curl, jq and a running, seeded testbed (bootstrap/README.md "Bootstrap against the testbed").
set -euo pipefail
cd "$(dirname "$0")/.."

H=http://localhost:9110
A=(-s -u admin:admin)
TESTBED=../sonarqube-iac-testbed
LOCAL=.mise.local.toml

curl "${A[@]}" -f "$H/api/system/status" | jq -e '.status == "UP"' >/dev/null || { echo "testbed not UP at $H" >&2; exit 1; }

# Token user admin needs Browse on every project; a group of its own keeps it out of the generated data.
# create / add_user fail harmlessly when they already exist.
curl "${A[@]}" -o /dev/null -X POST "$H/api/user_groups/create" -d name=iac-bootstrap
curl "${A[@]}" -o /dev/null -X POST "$H/api/user_groups/add_user" -d name=iac-bootstrap -d login=admin
echo "granting Browse on every private project (~2 min) ..."
for p in $(seq 1 20); do  # ps=500: up to 10000 projects
  keys=$(curl "${A[@]}" "$H/api/projects/search?ps=500&p=$p&visibility=private&qualifiers=TRK" | jq -r '.components[].key')
  [[ -n "$keys" ]] || break
  echo "$keys"
done | xargs -P 8 -I{} curl "${A[@]}" -o /dev/null -X POST "$H/api/permissions/add_group" \
  -d groupName=iac-bootstrap -d permission=user --data-urlencode projectKey={}

mkdir -p .bootstrap/raw/github
sed 's/^ignore_groups: \[Anyone\]$/ignore_groups: [Anyone, iac-bootstrap]/' bootstrap/bootstrap.yaml > .bootstrap/settings.yaml
grep -q '^ignore_groups: \[Anyone, iac-bootstrap\]$' .bootstrap/settings.yaml || { echo "ignore_groups not set in .bootstrap/settings.yaml" >&2; exit 1; }
cp "$TESTBED"/seed/out/github/*.json .bootstrap/raw/github/

token=$(curl "${A[@]}" -X POST "$H/api/user_tokens/generate" -d "name=iac-$(date +%s)" | jq -er .token)
[[ -f $LOCAL ]] || cp .mise.local.toml.example "$LOCAL"
chmod 600 "$LOCAL"
sed -i -e "s|^SONAR_HOST = .*|SONAR_HOST = \"$H\"|" -e "s|^SONAR_TOKEN = .*|SONAR_TOKEN = \"$token\"|" "$LOCAL"
grep -q '^SETTINGS = ' "$LOCAL" || sed -i 's|^\[env\]$|[env]\nSETTINGS = ".bootstrap/settings.yaml"   # bootstrap/testbed.sh|' "$LOCAL"
mise trust -q .

cat <<EOF
Connected to $H. Next, as in the standard case (bootstrap/README.md), except that GitHub is not fetched:
  NO_GITHUB=1 mise run bootstrap -- fetch    # .bootstrap/raw/sonarqube/unreadable.json must be []
  mise run bootstrap -- transform            # reads the fake GitHub files
  FORCE=1 mise run bootstrap -- generate
EOF
