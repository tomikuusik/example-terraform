"""Turn a parsed "SonarQube project request" issue into a project file.

Reads the JSON produced by stefanbuck/github-issue-parser from an environment variable
(default ISSUE_JSON), validates it against schemas/project.schema.json and creates or
updates projects/<team>/<KEY with ':' -> '_'>.yaml. Issue content is treated as data
only: it is never executed, and nothing outside projects/ is written.

  ISSUE_JSON='{"action":"create","team":"team_x","key":"my-org:my-repo","name":"My Repo"}' \\
    uv run python -m tools.ci.issue_to_project
  uv run python -m tools.ci.issue_to_project --self-test
"""

import argparse
import copy
import json
import os
import re
import sys
import tempfile
from pathlib import Path

import jsonschema
import yaml

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG = {
    "env_var": "ISSUE_JSON",
    "projects_dir": "projects",
    "schema": "schemas/project.schema.json",
}
KEEP = "(keep / team default)"  # dropdown value meaning "don't set"


class RequestError(Exception):
    pass


def answer(issue: dict, field: str) -> str:
    value = issue.get(field) or ""
    value = value.strip() if isinstance(value, str) else ""
    return "" if value in ("_No response_", "None", KEEP) else value


def find_project(projects_dir: Path, key: str) -> Path | None:
    for path in projects_dir.glob("*/*.yaml"):
        if (yaml.safe_load(path.read_text()) or {}).get("key") == key:
            return path
    return None


def apply_request(issue: dict, projects_dir: Path, schema: dict) -> tuple[str, str, Path]:
    action, team, key = answer(issue, "action"), answer(issue, "team"), answer(issue, "key")
    if action not in ("create", "update"):
        raise RequestError(f"action must be create or update, got {action!r}")
    if not re.fullmatch(schema["properties"]["key"]["pattern"], key):
        raise RequestError(f"invalid project key {key!r} (expected <org>:<repo_name>)")
    teams = schema["definitions"]["team"]["enum"]
    if team not in teams:
        raise RequestError(f"unknown team {team!r}; known: {', '.join(teams)}")

    target = projects_dir / team / f"{key.replace(':', '_')}.yaml"
    existing = find_project(projects_dir, key)
    if action == "create" and existing:
        raise RequestError(f"{key} already exists in {existing} - use action 'update'")
    if action == "update":
        if not existing:
            raise RequestError(f"{key} does not exist - use action 'create'")
        if existing.resolve() != target.resolve():
            raise RequestError(f"{key} lives in {existing}; moving between teams is a manual PR (see README)")

    data = yaml.safe_load(existing.read_text()) if existing else {"key": key}
    if name := answer(issue, "name"):
        data["name"] = name
    for field in ("sof_code", "service_id"):
        if value := answer(issue, field):
            data[field] = value
    if gate := answer(issue, "quality_gate"):
        data["quality_gate"] = gate
    for field in issue:
        if field.startswith("profile_") and (slug := answer(issue, field)):
            data.setdefault("quality_profiles", {})[field.removeprefix("profile_")] = slug
    if tags := answer(issue, "tags"):
        data["tags"] = sorted({t.strip().lower() for t in tags.split(",") if t.strip()})
    if roles := answer(issue, "group_roles"):
        for line in filter(None, (l.strip() for l in roles.splitlines())):
            group, sep, perm_set = line.rpartition(":")
            if not sep or not group.strip():
                raise RequestError(f"group permission line {line!r} must look like '<group>: <permission set>'")
            data.setdefault("group_roles", {})[group.strip()] = perm_set.strip()

    errors = sorted(jsonschema.Draft7Validator(schema).iter_errors(data), key=str)
    if errors:
        raise RequestError("; ".join(f"{'/'.join(map(str, e.path)) or '(root)'}: {e.message}" for e in errors))

    target.parent.mkdir(parents=True, exist_ok=True)
    depth = "../" * (len(target.relative_to(projects_dir).parts))  # projects/<team>/ -> ../../
    header = f"# yaml-language-server: $schema={depth}schemas/project.schema.json\n"
    target.write_text(header + yaml.safe_dump(data, sort_keys=False, allow_unicode=True))
    return action, key, target


def self_test(schema: dict) -> None:
    # Independent of the current data: one team and one permission set of our own.
    schema = copy.deepcopy(schema)
    schema["definitions"]["team"]["enum"] = ["team_x"]
    schema["properties"]["group_roles"]["additionalProperties"]["enum"] = ["reader"]
    with tempfile.TemporaryDirectory() as tmp:
        projects = Path(tmp)
        (projects / "team_x").mkdir()
        req = {"action": "create", "team": "team_x", "key": "my-org:demo", "name": "Demo", "tags": "B, a, b",
               "sof_code": "SOF-1", "service_id": "42", "group_roles": "Team Search: reader", "quality_gate": KEEP}
        _, _, path = apply_request(req, projects, schema)
        written = yaml.safe_load(path.read_text())
        assert written == {"key": "my-org:demo", "name": "Demo", "sof_code": "SOF-1", "service_id": "42", "tags": ["a", "b"],
                           "group_roles": {"Team Search": "reader"}}, written
        for bad in ({**req, "action": "create"}, {**req, "action": "update", "key": "my-org:nope"},
                    {**req, "action": "update", "group_roles": "x: superuser"}, {**req, "key": "bad key"}):
            try:
                apply_request(bad, projects, schema)
            except RequestError:
                continue
            raise AssertionError(f"should have failed: {bad}")
    print("self-test ok")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--env-var", default=CONFIG["env_var"], help="variable holding the issue JSON (default: %(default)s)")
    p.add_argument("--projects-dir", default=CONFIG["projects_dir"])
    p.add_argument("--schema", default=CONFIG["schema"])
    p.add_argument("--github-output", help="append action=/key= to this file (GitHub Actions $GITHUB_OUTPUT)")
    p.add_argument("--self-test", action="store_true", help="run built-in checks in a temp dir and exit")
    args = p.parse_args()

    schema = json.loads(Path(args.schema).read_text())
    if args.self_test:
        return self_test(schema)
    try:
        issue = json.loads(os.environ[args.env_var])
        action, key, path = apply_request(issue, Path(args.projects_dir), schema)
    except KeyError:
        sys.exit(f"environment variable {args.env_var} is not set")
    except (json.JSONDecodeError, RequestError) as e:
        sys.exit(f"invalid request: {e}")
    print(f"{action}d {path}")
    if args.github_output:
        with open(args.github_output, "a") as f:
            f.write(f"action={action}\nkey={key}\n")


if __name__ == "__main__":
    main()
