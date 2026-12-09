"""The actions of the issue form, one handler each, in a registry: the form offers the registered names and
`sonar-iac issue` runs the one a request names. A new action is one Action subclass with @action, and its test.

Issue content is treated as data only: it reaches HCL only as escaped strings, never as an expression.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from sonar_iac import folders
from sonar_iac.common import Json
from sonar_iac.hcl import Ref
from sonar_iac.projects import (
    FORGET_PLAN,
    RENAME_PLAN,
    RESERVED_TEAMS,
    Project,
    drop_moved_from,
    drop_team_service_tag,
    own_list,
    put,
    service_tag,
    set_list,
    set_tag,
)
from sonar_iac.rename_project import RenameError, rename
from sonar_iac.repository import Repository, TeamFolder

KEEP = "(keep / team default)"
TEAM_NAME = re.compile(r"^[a-z0-9][a-z0-9_]*$")
TAG = re.compile(r"^[a-zA-Z0-9._+#-]+$")
TAG_FIELDS = {"sof_code": "sof-", "service_id": "service-"}


class RequestError(Exception):
    pass


@dataclass(frozen=True)
class Request:
    """A parsed issue form: field id => what the requester entered."""
    issue: Json

    def answer(self, field: str) -> str:
        """The field's text; "" for no answer, GitHub's placeholders and KEEP."""
        value = self.issue.get(field) or ""
        value = value.strip() if isinstance(value, str) else ""
        return "" if value in ("_No response_", "None", KEEP) else value


@dataclass(frozen=True)
class Context:
    repo: Repository
    offers: Json


@dataclass(frozen=True)
class Result:
    action: str
    key: str
    path: Path
    note: str = ""


class Action:
    name: ClassVar[str]

    def run(self, request: Request, ctx: Context) -> Result:
        """Change the data files; RequestError (nothing written) for a request that can't be carried out."""
        raise NotImplementedError


ACTIONS: dict[str, Action] = {}


def action(cls: type[Action]) -> type[Action]:
    """Register the handler under its name."""
    ACTIONS[cls.name] = cls()
    return cls


def edit(p: Project, request: Request, offers: Json) -> None:
    """The request's fields into the project's attributes; RequestError for a value the platform does not offer."""
    if tags := request.answer("tags"):
        new = sorted({t.strip().lower() for t in tags.split(",") if t.strip()})
        if bad := [t for t in new if not TAG.match(t)]:
            raise RequestError(f"invalid tags {', '.join(bad)} (letters, digits, . _ + # -)")
        if bad := [t for t in new if t.startswith(tuple(TAG_FIELDS.values()))]:
            raise RequestError(f"tags {', '.join(bad)}: the prefixes {', '.join(TAG_FIELDS.values())} are set by the SOF code and Service ID fields")
        kept = [t for t in own_list(p.attrs, "tags") if str(t).startswith(tuple(TAG_FIELDS.values()))]
        set_list(p.attrs, "tags", new + kept)
    for field, prefix in TAG_FIELDS.items():
        if value := request.answer(field):
            if not TAG.match(prefix + value):
                raise RequestError(f"invalid {field} {value!r}")
            set_tag(p.attrs, prefix, value.lower())
    if gate := request.answer("quality_gate"):
        if gate not in offers["gates"]:
            raise RequestError(f"unknown quality gate {gate!r}; known: {', '.join(offers['gates'])}")
        p.attrs["quality_gate"] = Ref(f"var.gates.{gate}.name")
    for field in request.issue:
        if field.startswith("profile_") and (profile := request.answer(field)):
            lang = field.removeprefix("profile_")
            if profile not in offers["profiles"].get(lang, []):
                raise RequestError(f"unknown {lang} quality profile {profile!r}")
            put(p.attrs, "quality_profiles", {lang: Ref(f"var.profiles.{profile}.name")})
    if roles := request.answer("group_roles"):
        entries = {}
        for line in filter(None, (line.strip() for line in roles.splitlines())):
            group, sep, perm_set = line.rpartition(":")
            if not sep or not group.strip():
                raise RequestError(f"group permission line {line!r} must look like '<group>: <permission set>'")
            if perm_set.strip() not in offers["permission_sets"]:
                raise RequestError(f"unknown permission set {perm_set.strip()!r}; known: {', '.join(offers['permission_sets'])}")
            entries[group.strip()] = perm_set.strip()
        put(p.attrs, "group_roles", entries)


class ProjectAction(Action):
    """An action on one project of one team: the key and the team are checked, the project looked up."""

    new_key: ClassVar[bool] = False

    def run(self, request: Request, ctx: Context) -> Result:
        team, key = request.answer("team"), request.answer("key")
        if not re.fullmatch(ctx.offers["key_pattern"], key):
            raise RequestError(f"invalid project key {key!r} (pattern {ctx.offers['key_pattern']})")
        if self.new_key:
            for env, pattern in ctx.repo.key_patterns().items():
                if not re.fullmatch(pattern, key):
                    raise RequestError(f"invalid project key {key!r} in {ctx.repo.cfg.environments_dir.as_posix()}/{env} (pattern {pattern})")
        if team not in ctx.offers["teams"]:
            raise RequestError(f"unknown team {team!r}; known: {', '.join(ctx.offers['teams'])}")
        try:
            return self.handle(request, ctx, ctx.repo.projects.team(team), key, ctx.repo.projects.find(key))
        except ValueError as e:
            raise RequestError(str(e)) from None

    def handle(self, request: Request, ctx: Context, team: TeamFolder, key: str, existing: Project | None) -> Result:
        raise NotImplementedError


def written(name: str, key: str, p: Project, old_text: str, ctx: Context) -> Result:
    """Write an edited project and the folders' generated files; the note says when the old file's comments went."""
    ctx.repo.projects.write(p)
    folders.update(ctx.repo)
    dropped = re.search(r"^\s*(#|//)", old_text, re.M)
    return Result(name, key, p.path, f"The file's comments are not kept: restore any that matter in {p.path}." if dropped else "")


@action
class Create(ProjectAction):
    name = "create"
    new_key = True

    def handle(self, request: Request, ctx: Context, team: TeamFolder, key: str, existing: Project | None) -> Result:
        if existing:
            raise RequestError(f"{key} already exists in {existing.path} - use action 'update'")
        if held := [e.relative_to(ctx.repo.root).as_posix() for e, m in ctx.repo.unmanaged().items() if key in m]:
            raise RequestError(f"{key} is a SonarQube project not onboarded yet (the catch-all of {', '.join(held)}): onboard it into its "
                               "environment's own team folder with the bootstrap, then `sonar-iac promote`, not with create")
        if (target := team.file_for(key)).exists():
            raise RequestError(f"{target} already exists for another project key - pick another key or a manual PR")
        p = ctx.repo.projects.new(team, key)
        if not (name := request.answer("name")):
            raise RequestError("create needs a project name")
        p.attrs["name"] = name
        edit(p, request, ctx.offers)
        drop_moved_from(team.moved_file, f"module.{p.module}")
        return written(self.name, key, p, "", ctx)


@action
class Update(ProjectAction):
    name = "update"

    def handle(self, request: Request, ctx: Context, team: TeamFolder, key: str, existing: Project | None) -> Result:
        if not existing:
            raise RequestError(f"{key} does not exist - use action 'create'")
        if not team.holds(existing):
            raise RequestError(f"{key} lives in {existing.path}; use action 'move' to change its team")
        old_text = existing.path.read_text()
        if (name := request.answer("name")) and name != existing.attrs.get("name"):
            raise RequestError(f"{key}: the name is set at creation only; rename the project in the SonarQube UI")
        edit(existing, request, ctx.offers)
        return written(self.name, key, existing, old_text, ctx)


def in_team(key: str, team: TeamFolder, existing: Project | None) -> Project:
    """The project, which must be in the team the request names."""
    if existing is None:
        raise RequestError(f"{key} does not exist")
    if not team.holds(existing):
        raise RequestError(f"{key} lives in {existing.path}, not in team {team.name!r}")
    return existing


@action
class Rename(ProjectAction):
    name = "rename"

    def handle(self, request: Request, ctx: Context, team: TeamFolder, key: str, existing: Project | None) -> Result:
        in_team(key, team, existing)
        if not (new_key := request.answer("new_key")):
            raise RequestError("rename needs a new project key")
        try:
            path, _, moved = rename(ctx.repo, key, new_key, ctx.repo.key_patterns())
        except RenameError as e:
            raise RequestError(str(e)) from None
        return Result(self.name, key, path, "Renamed in place: " + (f"moved block in {moved}" if moved else "the module name is unchanged, no moved block") + f"; the plan must show {RENAME_PLAN}.")


@action
class Move(ProjectAction):
    name = "move"

    def handle(self, request: Request, ctx: Context, team: TeamFolder, key: str, existing: Project | None) -> Result:
        if existing is None or not team.holds(existing):
            raise RequestError(f"{key} is not in team {team.name!r}" + (f" but in {existing.path}" if existing else ""))
        teams, new_team = ctx.offers["teams"], request.answer("new_team")
        if new_team not in teams or new_team == team.name:
            raise RequestError(f"move needs another team as new_team; known: {', '.join(teams)}")
        drop_team_service_tag(existing.attrs, TeamFolder(existing.path.parent).values())
        service_tag(existing.attrs, new_team)
        new = ctx.repo.projects.move(existing, ctx.repo.projects.team(new_team))
        folders.update(ctx.repo)
        files, lost = ctx.repo.root_moves(existing, new)
        note = "Moved: " + (f"moved block in {', '.join(map(str, files))}; " if files else "") + "the plan must show a move, 0 to destroy."
        if lost:
            envs = ", ".join(f"{ctx.repo.cfg.environments_dir.as_posix()}/{e}" for e in lost)
            note += f" **Before merging:** {envs} call only {team.name}: the plan there would delete the project."
        return Result(self.name, key, new.path, note)


@action
class Delete(ProjectAction):
    name = "delete"

    def handle(self, request: Request, ctx: Context, team: TeamFolder, key: str, existing: Project | None) -> Result:
        p = in_team(key, team, existing)
        moved = ctx.repo.projects.delete(p)
        folders.update(ctx.repo)
        return Result(self.name, key, p.path, f"Forgotten, not destroyed: removed block in {moved.relative_to(ctx.repo.root)}. Expect {FORGET_PLAN}.")


@action
class Team(Action):
    """A new team folder whose _team.tf holds the request's values; its projects use them as local.team."""
    name = "team"

    def run(self, request: Request, ctx: Context) -> Result:
        name = request.answer("team_name")
        if not TEAM_NAME.match(name):
            raise RequestError(f"invalid team folder {name!r} (lower-case letters, digits and _, not starting with _)")
        if name in RESERVED_TEAMS:
            raise RequestError(f"team folder {name!r} is reserved: it names a data folder")
        folder = ctx.repo.projects.team(name)
        if folder.exists():
            raise RequestError(f"team folder {name} exists already")
        shared = Project(folder.team_file, "", {})
        edit(shared, request, ctx.offers)
        service_tag(shared.attrs, name)
        path = folder.create(shared.attrs)
        folders.update(ctx.repo)
        return Result(self.name, name, path, f"New team folder {folder.path.relative_to(ctx.repo.root)}: the plan changes nothing until a project uses it.")
