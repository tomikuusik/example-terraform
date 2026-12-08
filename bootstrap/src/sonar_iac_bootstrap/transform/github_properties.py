"""Parse the raw GitHub custom properties (sonar-iac-bootstrap fetch-github) into one map
"<org>:<repo_name>" => {sof_code, service_id}. Offline.

  uv run sonar-iac-bootstrap transform-properties

Which GitHub custom property holds which value is set in bootstrap.yaml
(github.properties: {sof_code: <property name>, service_id: <property name>}). Every
repository is kept - one without the properties maps to {} - so the match can tell "no repo"
from "repo without service_id". Multi-value properties are reported and skipped.
"""

import argparse
import json
from pathlib import Path

from sonar_iac.command import Command
from sonar_iac.common import Json, load_yaml

CONFIG: Json = {
    "settings": "bootstrap/bootstrap.yaml",
    "raw": ".bootstrap/raw/github",
    "out": ".bootstrap/derived/github_properties.json",
    "properties": {"sof_code": "sof_code", "service_id": "service_id"},
}


def parse(repos: list[Json], properties: dict[str, str]) -> tuple[dict[str, Json], list[str]]:
    """Returns ("org:repo" => {field: value}, problems)."""
    out, problems = {}, []
    for repo in repos:
        org, name = repo["repository_full_name"].split("/", 1)
        values = {p["property_name"]: p["value"] for p in repo.get("properties", [])}
        fields = {}
        for field, prop in properties.items():
            value = values.get(prop)
            if isinstance(value, list):
                problems.append(f"{org}/{name}: {prop} has several values {value} - skipped")
            elif value not in (None, ""):
                fields[field] = str(value)
        out[f"{org}:{name}"] = fields
    return out, problems


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--settings", default=CONFIG["settings"], help="settings with github.properties (default: %(default)s)")
    p.add_argument("--raw", default=CONFIG["raw"], help="raw GitHub files (default: %(default)s)")
    p.add_argument("--out", default=CONFIG["out"], help="output JSON (default: %(default)s)")


def run(args: argparse.Namespace) -> None:
    properties = load_yaml(Path(args.settings)).get("github", {}).get("properties") or CONFIG["properties"]
    repos = [r for f in sorted(Path(args.raw).glob("*.json")) for r in json.loads(f.read_text())]
    result, problems = parse(repos, properties)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(f"{len(repos)} repositories, {sum(1 for v in result.values() if 'service_id' in v)} with service_id -> {out}")
    for line in problems:
        print(f"  {line}")


COMMAND = Command("transform-properties", "Raw GitHub custom properties -> <org>:<repo> => {sof_code, service_id}", arguments, run, __doc__)
