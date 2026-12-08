"""Turn a parsed "SonarQube project request" issue into a change of the data files.

Reads the JSON produced by stefanbuck/github-issue-parser from an environment variable
(default ISSUE_JSON) and, by its action:
  create / update  data/projects/<team>/<KEY with ':' -> '_'>.tf, one module block; checked against the platform
                   data and the module names in data/ (issue_form.py collect); values the team's _team.tf
                   has are local.team references
  rename           sonar-iac rename: the file, applications / portfolios, a moved block
  move             to the team new_team (src/sonar_iac/projects.py move; a team s<N> sets the tag service-<N>), with a moved block in each environment that
                   calls both team folders; the note names environments that call only the old one
  delete           removes the file and the key from applications / portfolios; the state must
                   forget the project before the apply (`note`, in the PR body) - it stays in SonarQube
  team             a new folder data/projects/<team_name>/ whose _team.tf holds the request's values (an s<N> team
                   also the tag service-<N>); its projects use them as local.team (`key` output: the team)
Issue content is treated as data only: it reaches HCL only as escaped strings, never as an expression.
Then the folders' generated files (sonar-iac folders).

  ISSUE_JSON='{"action":"create","team":"team_x","key":"my-org:my-repo","name":"My Repo"}' \\
    uv run sonar-iac issue
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

from sonar_iac import folders
from sonar_iac.command import Command
from sonar_iac.common import Json
from sonar_iac.hcl import Ref
from sonar_iac.issue_form import KEEP, collect
from sonar_iac.platform import ENV_DIR
from sonar_iac.projects import (
    FIELDS,
    PROJECTS,
    RENAME_PLAN,
    SOURCE,
    Project,
    delete,
    file_for,
    find_project,
    free_module,
    move,
    own_list,
    put,
    read,
    root_moves,
    service_tag,
    set_list,
    set_tag,
    team_file,
    team_values,
)
from sonar_iac.rename_project import RenameError, key_patterns, rename

CONFIG: Json = {
    "env_var": "ISSUE_JSON",
    "root": ".",
}
ACTIONS = ("create", "update", "rename", "move", "delete", "team")
TEAM_NAME = re.compile(r"^[a-z0-9][a-z0-9_]*$")  # a module label part; _<name> folders are the bootstrap's
TAG = re.compile(r"^[a-zA-Z0-9._+#-]+$")
TAG_FIELDS = {"sof_code": "sof-", "service_id": "service-"}


class RequestError(Exception):
    pass


def answer(issue: Json, field: str) -> str:
    value = issue.get(field) or ""
    value = value.strip() if isinstance(value, str) else ""
    return "" if value in ("_No response_", "None", KEEP) else value


def apply_request(issue: Json, root: Path) -> tuple[str, str, Path, str]:
    """Returns (action, key, the file written or deleted, note): the moved file of a rename, the state command of a
    delete, the dropped-comments note of an update, else ""."""
    d = collect(root / ENV_DIR, root / "data")
    action, team, key = answer(issue, "action"), answer(issue, "team"), answer(issue, "key")
    if action not in ACTIONS:
        raise RequestError(f"action must be one of {', '.join(ACTIONS)}, got {action!r}")
    if action == "team":
        return new_team(answer(issue, "team_name"), issue, d, root)
    if not re.fullmatch(d["key_pattern"], key):
        raise RequestError(f"invalid project key {key!r} (pattern {d['key_pattern']})")
    if team not in d["teams"]:
        raise RequestError(f"unknown team {team!r}; known: {', '.join(d['teams'])}")
    projects, folder = root / PROJECTS, root / PROJECTS / team
    try:
        existing = find_project(projects, key)
        if action in ("rename", "delete"):
            return rename_or_delete(action, key, answer(issue, "new_key"), root, folder, existing)
        if action == "move":
            return move_to(key, answer(issue, "new_team"), root, folder, existing, d["teams"])
        if action == "create":
            if existing:
                raise RequestError(f"{key} already exists in {existing.path} - use action 'update'")
            target = file_for(folder, key)
            if target.exists():
                raise RequestError(f"{target} already exists for another project key - pick another key or a manual PR")
            p = Project(target, free_module(folder, key), {"source": SOURCE, "key": key, "conventions": Ref("var.conventions")}
                        | {f: Ref(f"local.team.{f}") for f in FIELDS if f in team_values(folder)})
            if not (name := answer(issue, "name")):
                raise RequestError("create needs a project name")
            p.attrs["name"] = name
            old_text = ""
        else:
            if not existing:
                raise RequestError(f"{key} does not exist - use action 'create'")
            if existing.path.parent.resolve() != folder.resolve():
                raise RequestError(f"{key} lives in {existing.path}; use action 'move' to change its team")
            p, old_text = existing, existing.path.read_text()
            if (name := answer(issue, "name")) and name != p.attrs.get("name"):
                raise RequestError(f"{key}: the name is set at creation only; rename the project in the SonarQube UI")
        edit(p, issue, d)
    except ValueError as e:
        raise RequestError(str(e)) from None

    p.write()
    folders.update(root)
    dropped = re.search(r"^\s*(#|//)", old_text, re.M)
    return action, key, p.path, f"The file's comments are not kept: restore any that matter in {p.path}." if dropped else ""


def edit(p: Project, issue: Json, d: Json) -> None:
    """The request's fields into the project's attributes; RequestError for a value the platform does not offer."""
    if tags := answer(issue, "tags"):
        new = sorted({t.strip().lower() for t in tags.split(",") if t.strip()})
        if bad := [t for t in new if not TAG.match(t)]:
            raise RequestError(f"invalid tags {', '.join(bad)} (letters, digits, . _ + # -)")
        kept = [t for t in own_list(p.attrs, "tags") if str(t).startswith(tuple(TAG_FIELDS.values()))]
        set_list(p.attrs, "tags", new + kept)
    for field, prefix in TAG_FIELDS.items():
        if value := answer(issue, field):
            if not TAG.match(prefix + value):
                raise RequestError(f"invalid {field} {value!r}")
            set_tag(p.attrs, prefix, value.lower())
    if gate := answer(issue, "quality_gate"):
        if gate not in d["gates"]:
            raise RequestError(f"unknown quality gate {gate!r}; known: {', '.join(d['gates'])}")
        p.attrs["quality_gate"] = Ref(f"var.gates.{gate}.name")
    for field in issue:
        if field.startswith("profile_") and (profile := answer(issue, field)):
            lang = field.removeprefix("profile_")
            if profile not in d["profiles"].get(lang, []):
                raise RequestError(f"unknown {lang} quality profile {profile!r}")
            put(p.attrs, "quality_profiles", {lang: Ref(f"var.profiles.{profile}.name")})
    if roles := answer(issue, "group_roles"):
        entries = {}
        for line in filter(None, (line.strip() for line in roles.splitlines())):
            group, sep, perm_set = line.rpartition(":")
            if not sep or not group.strip():
                raise RequestError(f"group permission line {line!r} must look like '<group>: <permission set>'")
            if perm_set.strip() not in d["permission_sets"]:
                raise RequestError(f"unknown permission set {perm_set.strip()!r}; known: {', '.join(d['permission_sets'])}")
            entries[group.strip()] = perm_set.strip()
        put(p.attrs, "group_roles", entries)


def new_team(name: str, issue: Json, d: Json, root: Path) -> tuple[str, str, Path, str]:
    if not TEAM_NAME.match(name):
        raise RequestError(f"invalid team folder {name!r} (lower-case letters, digits and _, not starting with _)")
    folder = root / PROJECTS / name
    if folder.exists():
        raise RequestError(f"team folder {name} exists already")
    team = Project(folder / "_team.tf", "", {})
    edit(team, issue, d)
    service_tag(team.attrs, name)
    folder.mkdir(parents=True)
    team.path.write_text(team_file(team.attrs))
    folders.update(root)
    return "team", name, team.path, f"New team folder {folder.relative_to(root)}: the plan changes nothing until a project uses it."


def rename_or_delete(action: str, key: str, new_key: str, root: Path, folder: Path, existing: Project | None) -> tuple[str, str, Path, str]:
    if existing is None:
        raise RequestError(f"{key} does not exist")
    if existing.path.parent.resolve() != folder.resolve():
        raise RequestError(f"{key} lives in {existing.path}, not in team {folder.name!r}")
    if action == "rename":
        if not new_key:
            raise RequestError("rename needs a new project key")
        try:
            path, _, moved = rename(root, key, new_key, key_patterns(root))
        except RenameError as e:
            raise RequestError(str(e)) from None
        return action, key, path, f"Renamed in place: moved block in {moved}; the plan must show {RENAME_PLAN}."
    cmd = delete(root / "data", read(existing.path))
    folders.update(root)
    return action, key, existing.path, f"Before the apply, forget the project (it stays in SonarQube; delete it there if wanted): {cmd}"


def move_to(key: str, new_team: str, root: Path, folder: Path, existing: Project | None, teams: list[str]) -> tuple[str, str, Path, str]:
    if existing is None or existing.path.parent.resolve() != folder.resolve():
        raise RequestError(f"{key} is not in team {folder.name!r}" + (f" but in {existing.path}" if existing else ""))
    if new_team not in teams or new_team == folder.name:
        raise RequestError(f"move needs another team as new_team; known: {', '.join(teams)}")
    service_tag(existing.attrs, new_team)
    new = move(existing, root / PROJECTS / new_team)
    folders.update(root)  # teams.tf calls every team folder before root_moves reads it
    written, lost = root_moves(root, existing, new)
    note = "Moved: " + (f"moved block in {', '.join(map(str, written))}; " if written else "") + "the plan must show a move, 0 to destroy."
    if lost:
        note += f" **Before merging:** {', '.join(f'environments/{e}' for e in lost)} call only {folder.name}: the plan there would delete the project."
    return "move", key, new.path, note


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--env-var", default=CONFIG["env_var"], help="variable holding the issue JSON (default: %(default)s)")
    p.add_argument("--root", default=CONFIG["root"], help="repository root (default: %(default)s)")
    p.add_argument("--github-output", help="append action=/key=/note= to this file (GitHub Actions $GITHUB_OUTPUT)")


def run(args: argparse.Namespace) -> None:
    try:
        issue = json.loads(os.environ[args.env_var])
        action, key, path, note = apply_request(issue, Path(args.root))
    except KeyError:
        sys.exit(f"environment variable {args.env_var} is not set")
    except (json.JSONDecodeError, RequestError) as e:
        sys.exit(f"invalid request: {e}")
    print(("created team folder of" if action == "team" else f"{action}d") + f" {path}" + (f"\n{note}" if note else ""))
    if args.github_output:
        with open(args.github_output, "a") as f:
            f.write(f"action={action}\nkey={key}\nnote={note}\n")


COMMAND = Command("issue", "Apply a parsed issue form ($ISSUE_JSON) to the data files: create, update, rename, move, delete, team", arguments, run, __doc__)
