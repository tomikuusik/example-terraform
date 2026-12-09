"""Promote an environment's own team folder to the shared data (SQ-156): move environments/<env>/projects/<team> to
data/projects/<team>, so every sharing root runs it, and take its projects out of every catch-all.

  mise run project:promote -- ENV TEAM

- The folder moves whole; each project file's `source` is rewritten for its new place (the file is rewritten: its
  comments are lost). The root it came from keeps the address module.team_<team>: its plan changes nothing.
- The team's keys leave every environments/<env>/unmanaged.auto.tfvars.json. Each root whose map held a key gets
  `moved` blocks in its moved_projects.tf, from module.unmanaged to the team's module: the project always; a group
  grant for each group of that root's `unmanaged_rules` the definition grants; the gate association when the rules
  and the definition both set a gate. The rest of the catch-all (the guide link, the grants and gate the definition
  does not set) is destroyed: SonarQube resets it.
- Then the folders' generated files (sonar-iac folders).

It refuses a missing folder, an existing data/projects/<team>, a sharing root with its own folder of that name, and a
key another team folder defines. Everything is checked before anything is written.
"""

import argparse
import json
import os
import sys
from pathlib import Path

from sonar_iac import folders
from sonar_iac.command import Command
from sonar_iac.common import Json
from sonar_iac.config import Config
from sonar_iac.hcl import ident, string
from sonar_iac.platform import UNMANAGED
from sonar_iac.projects import ROOT_MOVED, Project, append, moved_block, resolved
from sonar_iac.repository import Repository, TeamFolder

CATCH_ALL = "module.unmanaged"


class PromoteError(Exception):
    pass


def granted(attrs: Json, conventions: Json) -> set[str]:
    """The groups a resolved definition grants, as modules/project computes local.group_permissions."""
    roles = attrs.get("group_roles") or {}
    if not isinstance(roles, dict):
        raise ValueError(f"group_roles is an expression ({roles}) - promote by hand")
    unlisted = {"architectureadmin", *(("codeviewer", "user") if attrs.get("visibility", "private") == "public" else ())}
    excluded = attrs.get("exclude_standard_groups") or []
    sets = conventions.get("permission_sets", {})
    return {g for g, s in (conventions.get("standard_groups", {}) | roles).items() if g not in excluded and set(sets.get(s, [])) - unlisted}


def moves(p: Project, team: Json, module: str, rules: Json, conventions: Json) -> list[str]:
    """The moved blocks of one project from the catch-all to module.<module>.module.<its module>."""
    attrs, key, to = resolved(p.attrs, team), p.key, f"module.{module}.module.{p.module}"
    out = [moved_block(f"{CATCH_ALL}.sonarqube_project.this[{string(key)}]", f"{to}.sonarqube_project.this")]
    for g in sorted(set(rules.get("group_permissions") or {}) & granted(attrs, conventions)):
        out.append(moved_block(f"{CATCH_ALL}.sonarqube_permissions.groups[{string(f'{key}/{g}')}]", f"{to}.sonarqube_permissions.groups[{string(g)}]"))
    if rules.get("quality_gate") and attrs.get("quality_gate") is not None:
        out.append(moved_block(f"{CATCH_ALL}.sonarqube_qualitygate_project_association.this[{string(key)}]",
                               f"{to}.sonarqube_qualitygate_project_association.this[0]"))
    return out


def promote(repo: Repository, env: str, team: str) -> list[Path]:
    """Promote environments/<env>/projects/<team>; the files written or moved to."""
    root = repo.cfg.environment(env)
    src, dst = repo.own(root).team(team), repo.projects.team(team)
    rel = lambda path: path.relative_to(repo.root).as_posix()
    if team != Path(team).name or team.startswith(".") or not src.exists():
        raise PromoteError(f"no team folder {rel(src.path)}")
    if dst.exists():
        raise PromoteError(f"{rel(dst.path)} already exists")
    if clash := [rel(e / "projects" / team) for e in repo.sharing() if e != root and repo.own(e).team(team).exists()]:
        raise PromoteError(f"{', '.join(clash)} would be a second module team_{ident(team)} next to {rel(dst.path)}")
    try:
        projects, values = src.projects(), src.values()
        keys = {p.key for p in projects}
        if twice := sorted(f"{p.key!r} in {rel(p.path)}" for t in repo.team_folders() if t.path != src.path for p in t.projects() if p.key in keys):
            raise PromoteError(f"already defined: {', '.join(twice)}")
        maps = {e: m for e, m in repo.unmanaged().items() if keys & m.keys()}
        blocks = {e: [b for p in projects if p.key in m for b in moves(p, values, f"team_{ident(team)}", repo.platform(e.name).get("unmanaged_rules") or {}, repo.platform(e.name))]
                  for e, m in maps.items()}
    except ValueError as err:
        raise PromoteError(str(err)) from None

    old_source = Path(os.path.relpath(repo.cfg.modules / "project", src.path)).as_posix()
    dst.path.parent.mkdir(parents=True, exist_ok=True)
    src.path.rename(dst.path)
    written = [dst.path]
    for p in TeamFolder(dst.path).projects():
        if p.attrs.get("source") == old_source:
            p.attrs["source"] = Path(os.path.relpath(repo.cfg.modules / "project", dst.path)).as_posix()
            p.write()
    for e, m in maps.items():
        (e / UNMANAGED).write_text(json.dumps({"unmanaged": {k: v for k, v in m.items() if k not in keys}}, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
        for b in blocks[e]:
            append(e / ROOT_MOVED, b)
        written += [e / UNMANAGED, e / ROOT_MOVED]
    folders.update(repo)
    return written


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("environment", help="the environment whose projects/<team> moves to data/projects")
    p.add_argument("team", help="the team folder")


def run(args: argparse.Namespace, cfg: Config) -> None:
    repo = Repository(cfg)
    try:
        for path in promote(repo, cfg.environment_name(args.environment), args.team):
            print(f"wrote {path.relative_to(cfg.root).as_posix()}")
    except (PromoteError, ValueError) as e:
        sys.exit(str(e))
    print("Plan every environment: the one promoted from changes nothing; each whose map held a key shows moves, 0 to destroy.")


COMMAND = Command("promote", "Move an environment's own team folder to data/projects and its projects out of every catch-all map", arguments, run, __doc__)
