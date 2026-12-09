"""Promote an environment's own team folder to the shared data (SQ-156): move environments/<env>/projects/<team> to
data/projects/<team>, so every sharing root runs it, and its projects out of their catch-all.

  mise run project:promote -- ENV TEAM

- The folder moves whole; each project file's `source` is rewritten for its new place (the file is rewritten: its
  comments are lost). The root it came from keeps the address module.team_<team>: its plan changes nothing.
- Then sonar-iac folders: each sharing root whose catch-all map held a key now runs the folder, so the key leaves the
  map and its moves go to the root's moved_unmanaged.tf (folders.py).

It refuses a missing folder, an existing data/projects/<team>, a sharing root with its own folder of that name, and a
key another team folder defines. Everything is checked before anything is written.
"""

import argparse
import os
import sys
from pathlib import Path

from sonar_iac import folders
from sonar_iac.command import Command
from sonar_iac.config import Config
from sonar_iac.hcl import ident
from sonar_iac.repository import Repository, TeamFolder


class PromoteError(Exception):
    pass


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
        projects = src.projects()
        keys = {p.key for p in projects}
        if twice := sorted(f"{p.key!r} in {rel(p.path)}" for t in repo.team_folders() if t.path != src.path for p in t.projects() if p.key in keys):
            raise PromoteError(f"already defined: {', '.join(twice)}")
        for e, m in repo.unmanaged().items():
            folders.root_moves(repo, e, [p for p in projects if p.key in m])
    except ValueError as err:
        raise PromoteError(str(err)) from None

    old_source = Path(os.path.relpath(repo.cfg.modules / "project", src.path)).as_posix()
    dst.path.parent.mkdir(parents=True, exist_ok=True)
    src.path.rename(dst.path)
    for p in TeamFolder(dst.path).projects():
        if p.attrs.get("source") == old_source:
            p.attrs["source"] = Path(os.path.relpath(repo.cfg.modules / "project", dst.path)).as_posix()
            p.write()
    return [dst.path, *(repo.root / f for f in folders.update(repo))]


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
