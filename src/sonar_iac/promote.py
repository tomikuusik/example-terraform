"""Promote an environment's own team folder to the shared data (SQ-156): move environments/<env>/projects/<team> to
data/projects/<team>, so every sharing root runs it, and its projects out of their catch-all.

  mise run project:promote -- ENV TEAM

- The folder moves whole; each project file's `source` is rewritten for its new place (the file is rewritten: its
  comments are lost). The root it came from keeps the address module.team_<team>: its plan changes nothing.
- Then sonar-iac folders: each sharing root whose catch-all map held a key now runs the folder, so the key leaves the
  map and its moves go to the root's moved_unmanaged.tf (folders.py).

It refuses a missing folder, an existing data/projects/<team>, a sharing root with its own folder of that name, and a
key another team folder defines. Everything is checked before anything is written.

  mise run project:promote -- ENV --view KEY

moves the application or portfolio KEY of environments/<env>/applications or portfolios to data/ (SQ-171), keeping
its module name, with a moved block from module.own_<kind> in the root's moved_projects.tf. It refuses while a sharing
root has one of its projects neither in a team folder it runs nor in its catch-all map (a view may name a catch-all
project), while a portfolio names an application not in data/applications, and when data/ has the key or the module
name. A folder left without views is deleted. The view is new to every other sharing root: promote appends an import
block (id: the key) to its imports_promoted.tf, so a root whose instance has the view (prod, a copy of test) adopts it;
a root without it fails the plan on that import, and the block is deleted by hand. Delete the file once applied.
"""

import argparse
import os
import re
import sys
from pathlib import Path

from sonar_iac import folders
from sonar_iac.command import Command
from sonar_iac.config import Config
from sonar_iac.hcl import blocks, ident, modules
from sonar_iac.projects import ROOT_MOVED, append, moved_block

IMPORTS = "imports_promoted.tf"
from sonar_iac.repository import GENERATED, Repository, TeamFolder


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


def promote_view(repo: Repository, env: str, key: str) -> list[Path]:
    """Promote the view (application or portfolio) `key` of environments/<env>/applications or portfolios; the files
    written or moved to."""
    root, rel = repo.cfg.environment(env), lambda path: path.relative_to(repo.root).as_posix()
    found = [(k, f, m) for k in folders.VIEWS for f in sorted((root / k).glob("*.tf")) if f.name not in GENERATED
             for m, a in blocks(f, "module") if a.get("key") == key]
    if len(found) != 1:
        raise PromoteError(f"no view {key!r} in {rel(root)}/applications or portfolios" if not found else f"view {key!r} is in {len(found)} files")
    kind, src, module = found[0]
    data = repo.cfg.data / kind
    dst, taken = data / src.name, modules(data)
    if dst.exists() or module in taken or key in {a.get("key") for a in taken.values()}:
        raise PromoteError(f"{rel(data)} already has {key!r}, module {module} or {dst.name}: rename one")
    text = src.read_text()
    if missing := sorted(set(re.findall(r'var\.applications\["([^"]+)"\]', text)) - {a.get("key") for a in modules(repo.cfg.data / "applications").values()}):
        raise PromoteError(f"application {', '.join(missing)} is not in {rel(repo.cfg.data)}/applications: promote it first")
    maps = repo.unmanaged()
    for e in repo.sharing():
        code = {p.key for s in (repo.projects, repo.own(e)) for p in s.all()} | maps.get(e, {}).keys()
        if missing := sorted(set(re.findall(r'var\.projects\["([^"]+)"\]', text)) - code):
            raise PromoteError(f"{rel(e)} has {', '.join(missing)} neither in a team folder it runs nor in its catch-all: promote the team first")
    old, new = (Path(os.path.relpath(repo.cfg.modules / kind[:-1], d)).as_posix() for d in (src.parent, data))
    dst.write_text(re.sub(rf'^(\s*source\s*=\s*)"{re.escape(old)}"', lambda m: f'{m[1]}"{new}"', text, flags=re.M))
    src.unlink()
    if not [f for f in src.parent.glob("*.tf") if f.name not in GENERATED]:
        for f in src.parent.iterdir():
            f.unlink()
        src.parent.rmdir()
    append(root / ROOT_MOVED, moved_block(f"module.own_{kind}.module.{module}", f"module.{kind}.module.{module}"))
    imports = [e / IMPORTS for e in repo.sharing() if e != root]
    for f in imports:
        f.write_text((f.read_text() + "\n" if f.exists() else "")
                     + f'import {{\n  to = module.{kind}.module.{module}.sonarqube_{kind[:-1]}.this\n  id = "{key}"\n}}\n')
    return [dst, root / ROOT_MOVED, *imports, *(repo.root / f for f in folders.update(repo))]


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("environment", help="the environment whose projects/<team> moves to data/projects")
    p.add_argument("team", nargs="?", help="the team folder")
    p.add_argument("--view", metavar="KEY", help="instead of a team: the application or portfolio KEY of the environment's own applications/ or portfolios/")


def run(args: argparse.Namespace, cfg: Config) -> None:
    if (args.team is None) == (args.view is None):
        sys.exit("give a team folder or --view KEY")
    repo = Repository(cfg)
    try:
        env = cfg.environment_name(args.environment)
        for path in promote(repo, env, args.team) if args.team else promote_view(repo, env, args.view):
            print(f"wrote {path.relative_to(cfg.root).as_posix()}")
    except (PromoteError, ValueError) as e:
        sys.exit(str(e))
    if args.view:
        print(f"Plan {env}: a move into module.applications / module.portfolios, no change. Every other root imports the view "
              f"({IMPORTS}): a root whose instance lacks it fails on that import; delete the block there. Delete {IMPORTS} once applied.")
    else:
        print("Plan every environment: the one promoted from changes nothing; each whose map held a key shows moves, 0 to destroy.")


COMMAND = Command("promote", "Move an environment's own team folder to data/projects and its projects out of the catch-all; or a view (--view) to data/", arguments, run, __doc__)
