"""Change a project's key without replacing the project: the key and module name in its file, the file name, the
applications / portfolios that list it, and a `moved` block in the team folder's moved.tf so the plan renames the
project in place (module.<old> -> module.<new> inside the team's module).

  mise run project:rename -- OLD_KEY NEW_KEY

The new key must match `project_key_pattern` of every environment CI applies (data/projects goes to each).
The file is rewritten whole: its comments are lost. Apply, then the moved block may be deleted.
"""

import argparse
import re
import sys
from pathlib import Path

from sonar_iac import folders
from sonar_iac.command import Command
from sonar_iac.config import Config
from sonar_iac.projects import MOVED, RENAME_PLAN, append, moved_block
from sonar_iac.repository import Repository, TeamFolder


class RenameError(Exception):
    pass


def rename(repo: Repository, old: str, new: str, patterns: dict[str, str]) -> tuple[Path, list[Path], Path | None]:
    """Returns (the project file, the view files changed, the moved file; None when the module name stays and no block is needed). Checks everything before writing
    anything, so a refused rename changes nothing; the folders' generated files follow (sonar-iac folders)."""
    for env, pattern in patterns.items():
        if not re.fullmatch(pattern, new):
            raise RenameError(f"invalid project key {new!r} in {repo.cfg.environments_dir.as_posix()}/{env} (pattern {pattern})")
    try:
        p = repo.projects.find(old)
        if p is None:
            raise RenameError(f"no project file has key {old!r}")
        if other := repo.projects.find(new):
            raise RenameError(f"{new} already exists in {other.path}")
        if held := [e.relative_to(repo.root).as_posix() for e, m in repo.unmanaged().items() if new in m]:
            raise RenameError(f"{new} is a SonarQube project not onboarded yet (the catch-all of {', '.join(held)}): pick another key")
        team = TeamFolder(p.path.parent)
        target = team.file_for(new)
        if target.exists():
            raise RenameError(f"{target} already exists for another project key")
        views = repo.view_edits(old, new)
        module = team.free_module(new, but=p.path)
    except ValueError as e:
        raise RenameError(str(e)) from None

    old_path, old_module = p.path, p.module
    p.attrs["key"], p.module, p.path = new, module, target
    repo.projects.write(p)
    if old_path != target:
        old_path.unlink()
    for f, text in views.items():
        f.write_text(text)
    moved = target.parent / MOVED if module != old_module else None
    if moved:
        append(moved, moved_block(f"module.{old_module}", f"module.{module}"))
    folders.update(repo)
    return target, list(views), moved


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("old")
    p.add_argument("new")


def run(args: argparse.Namespace, cfg: Config) -> None:
    try:
        repo = Repository(cfg)
        path, views, moved = rename(repo, args.old, args.new, repo.key_patterns())
    except RenameError as e:
        sys.exit(f"not renamed: {e}")
    print(f"{args.old} -> {args.new}: {path}" + "".join(f", {v}" for v in views) + (f", moved block in {moved}" if moved else ""))
    print(f"Next: plan each environment - expect {RENAME_PLAN}.")


COMMAND = Command("rename", "Change a project key in place: file, applications / portfolios, moved block", arguments, run, __doc__)
