"""Parse the raw GitHub custom properties (tools/fetch/github.py) into one map
"<org>:<repo_name>" => {sof_code, service_id}. Offline.

  uv run python -m tools.transform.github_properties
  uv run python -m tools.transform.github_properties --self-test

Which GitHub custom property holds which value is set in bootstrap.yaml
(github.properties: {sof_code: <property name>, service_id: <property name>}). Every
repository is kept - one without the properties maps to {} - so the match can tell "no repo"
from "repo without service_id". Multi-value properties are reported and skipped.
"""

import argparse
import json
from pathlib import Path

from tools.lib.common import load_yaml

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG = {
    "settings": "bootstrap.yaml",
    "raw": ".bootstrap/raw/github",
    "out": ".bootstrap/derived/github_properties.json",
    "properties": {"sof_code": "sof_code", "service_id": "service_id"},  # field => GitHub property name
}


def parse(repos: list[dict], properties: dict[str, str]) -> tuple[dict[str, dict], list[str]]:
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


def self_test() -> None:
    repos = [
        {"repository_full_name": "acme/pay", "properties": [{"property_name": "sof", "value": "SOF-1"},
                                                            {"property_name": "svc", "value": "42"}]},
        {"repository_full_name": "acme/none", "properties": [{"property_name": "other", "value": "x"}]},
        {"repository_full_name": "acme/multi", "properties": [{"property_name": "sof", "value": ["a", "b"]},
                                                              {"property_name": "svc", "value": None}]},
    ]
    got, problems = parse(repos, {"sof_code": "sof", "service_id": "svc"})
    assert got == {"acme:pay": {"sof_code": "SOF-1", "service_id": "42"}, "acme:none": {}, "acme:multi": {}}, got
    assert len(problems) == 1 and "acme/multi" in problems[0], problems
    print("self-test ok")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--settings", default=CONFIG["settings"], help="settings with github.properties (default: %(default)s)")
    p.add_argument("--raw", default=CONFIG["raw"], help="raw GitHub files (default: %(default)s)")
    p.add_argument("--out", default=CONFIG["out"], help="output JSON (default: %(default)s)")
    p.add_argument("--self-test", action="store_true", help="run built-in checks and exit")
    args = p.parse_args()
    if args.self_test:
        return self_test()

    properties = load_yaml(Path(args.settings)).get("github", {}).get("properties") or CONFIG["properties"]
    repos = [r for f in sorted(Path(args.raw).glob("*.json")) for r in json.loads(f.read_text())]
    result, problems = parse(repos, properties)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(f"{len(repos)} repositories, {sum(1 for v in result.values() if 'service_id' in v)} with service_id -> {out}")
    for line in problems:
        print(f"  {line}")


if __name__ == "__main__":
    main()
