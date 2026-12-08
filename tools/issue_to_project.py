"""Turn a parsed "SonarQube project request" issue into a change of the data files.

Reads the JSON produced by stefanbuck/github-issue-parser from an environment variable
(default ISSUE_JSON) and, by its action:
  create / update  data/projects/<team>/<KEY with ':' -> '_'>.yaml, validated against schemas/project.schema.json
  rename           tools/rename_project.py: the file, applications / portfolios, a moved block
  delete           removes the file and the key from applications / portfolios; the state must
                   forget the project before the apply (`note`, in the PR body) - it stays in SonarQube
Issue content is treated as data only: it is never executed. Writes only data/
applications/ and portfolios/, and the moved file.

  ISSUE_JSON='{"action":"create","team":"team_x","key":"my-org:my-repo","name":"My Repo"}' \\
    uv run python -m tools.issue_to_project
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

import jsonschema
import yaml

from tools.lib.common import Json
from tools.lib.projects import RENAME_PLAN, append, delete, find_project
from tools.rename_project import RenameError, rename

CONFIG: Json = {
    "env_var": "ISSUE_JSON",
    "projects_dir": "data/projects",
    "schema": "schemas/project.schema.json",
    "moved": "modules/stack/moved.tf",
}
ACTIONS = ("create", "update", "rename", "delete")
KEEP = "(keep / team default)"


class RequestError(Exception):
    pass


def answer(issue: Json, field: str) -> str:
    value = issue.get(field) or ""
    value = value.strip() if isinstance(value, str) else ""
    return "" if value in ("_No response_", "None", KEEP) else value


def apply_request(issue: Json, projects_dir: Path, schema: Json) -> tuple[str, str, Path, str]:
    """Returns (action, key, the file written or deleted, extra): the moved block of a rename,
    the state command of a delete, the dropped-comments note of an update, else ""."""
    action, team, key = answer(issue, "action"), answer(issue, "team"), answer(issue, "key")
    if action not in ACTIONS:
        raise RequestError(f"action must be one of {', '.join(ACTIONS)}, got {action!r}")
    if not re.fullmatch(schema["properties"]["key"]["pattern"], key):
        raise RequestError(f"invalid project key {key!r} (expected <org>:<repo_name>)")
    teams = schema["definitions"]["team"]["enum"]
    if team not in teams:
        raise RequestError(f"unknown team {team!r}; known: {', '.join(teams)}")

    if action in ("rename", "delete"):
        return rename_or_delete(action, team, key, answer(issue, "new_key"), projects_dir, schema)

    target = projects_dir / team / f"{key.replace(':', '_')}.yaml"
    if target.resolve().parent != (projects_dir / team).resolve():
        raise RequestError(f"project key {key!r} would write outside {projects_dir / team}")
    existing = find_project(projects_dir, key)
    if action == "create" and existing:
        raise RequestError(f"{key} already exists in {existing} - use action 'update'")
    if action == "create" and target.exists():
        raise RequestError(f"{target} already exists for another project key - pick another key or a manual PR")
    if action == "update":
        if not existing:
            raise RequestError(f"{key} does not exist - use action 'create'")
        if existing.resolve() != target.resolve():
            raise RequestError(f"{key} lives in {existing}; moving between teams is a manual PR (see README)")

    data: Json = yaml.safe_load(existing.read_text()) if existing else {"key": key}
    if name := answer(issue, "name"):
        if existing and name != data.get("name"):
            raise RequestError(f"{key}: the name is set at creation only; rename the project in the SonarQube UI")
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
    depth = "../" * (len(target.relative_to(projects_dir).parts) + 1)
    header = f"# yaml-language-server: $schema={depth}schemas/project.schema.json\n"
    old_text = existing.read_text() if existing else ""
    target.write_text(header + yaml.safe_dump(data, sort_keys=False, allow_unicode=True))
    # a YAML comment starts at # after a space or a line start; inside a quoted value it is a false alarm
    dropped = action == "update" and re.search(r"(^|\s)#(?! yaml-language-server)", old_text, re.M)
    return action, key, target, f"The file's comments are not kept: restore any that matter in {target}." if dropped else ""


def rename_or_delete(action: str, team: str, key: str, new_key: str, projects_dir: Path, schema: Json) -> tuple[str, str, Path, str]:
    existing = find_project(projects_dir, key)
    if existing is None:
        raise RequestError(f"{key} does not exist")
    if existing.parent.resolve() != (projects_dir / team).resolve():
        raise RequestError(f"{key} lives in {existing}, not in team {team!r}")
    if action == "rename":
        if not new_key:
            raise RequestError("rename needs a new project key")
        try:
            path, _, block = rename(projects_dir.parent, key, new_key, {"main": schema["properties"]["key"]["pattern"]})  # the schema is main's (SQ-54)
        except RenameError as e:
            raise RequestError(str(e)) from None
        return action, key, path, block
    try:
        return action, key, existing, delete(projects_dir.parent, existing, key)
    except ValueError as e:
        raise RequestError(str(e)) from None


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--env-var", default=CONFIG["env_var"], help="variable holding the issue JSON (default: %(default)s)")
    p.add_argument("--projects-dir", default=CONFIG["projects_dir"])
    p.add_argument("--schema", default=CONFIG["schema"])
    p.add_argument("--moved", default=CONFIG["moved"], help="moved blocks of renames go here (default: %(default)s)")
    p.add_argument("--github-output", help="append action=/key= to this file (GitHub Actions $GITHUB_OUTPUT)")
    args = p.parse_args()

    schema = json.loads(Path(args.schema).read_text())
    try:
        issue = json.loads(os.environ[args.env_var])
        action, key, path, extra = apply_request(issue, Path(args.projects_dir), schema)
    except KeyError:
        sys.exit(f"environment variable {args.env_var} is not set")
    except (json.JSONDecodeError, RequestError) as e:
        sys.exit(f"invalid request: {e}")
    note = ""
    if action == "rename":
        append(Path(args.moved), extra)
        note = f"Renamed in place: moved block in {args.moved}; the plan must show {RENAME_PLAN}."
    elif action == "update":
        note = extra
    elif action == "delete":
        note = f"Before the apply, forget the project (it stays in SonarQube; delete it there if wanted): {extra}"
    print(f"{action}d {path}" + (f"\n{note}" if note else ""))
    if args.github_output:
        with open(args.github_output, "a") as f:
            f.write(f"action={action}\nkey={key}\nnote={note}\n")


if __name__ == "__main__":
    main()
