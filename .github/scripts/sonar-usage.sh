#!/usr/bin/env bash
# SonarQube's project list with lines of code, for `cleanup:candidates --usage` (JSON on stdout):
# [{key, name, lastAnalysisDate?, ncloc?}]. GET requests only. Needs SONAR_HOST and SONAR_TOKEN; the token
# needs Administer System, else api/projects/search lists only the projects it can browse.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
get() { curl -sSf --get -u "$SONAR_TOKEN:" "${SONAR_HOST%/}/api/$1" "${@:2}"; }

# shortcut: projects/search stops at 10,000 results; split by key prefix (q=) if an instance has more
p=1
while get projects/search -d qualifiers=TRK -d ps=500 -d "p=$p" >"$tmp/p$p.json" \
  && [ "$(jq '.components | length' "$tmp/p$p.json")" -eq 500 ]; do
  p=$((p + 1))
done
jq -s '[.[].components[] | {key, name} + (if .lastAnalysisDate then {lastAnalysisDate} else {} end)]' "$tmp"/p*.json >"$tmp/projects.json"

# measures/search takes at most 100 project keys per request
jq -r '.[].key' "$tmp/projects.json" | split -l 100 - "$tmp/keys."
for f in "$tmp"/keys.*; do
  get measures/search --data-urlencode "projectKeys=$(paste -sd, "$f")" -d metricKeys=ncloc >"$f.json"
done
jq -s '[.[].measures[]? | {(.component): .value}] | add // {}' "$tmp"/keys.*.json 2>/dev/null >"$tmp/ncloc.json" || echo '{}' >"$tmp/ncloc.json"
jq --slurpfile n "$tmp/ncloc.json" 'map(. + (if $n[0][.key] then {ncloc: $n[0][.key]} else {} end))' "$tmp/projects.json"
