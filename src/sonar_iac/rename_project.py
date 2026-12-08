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
from sonar_iac.common import Json
from sonar_iac.platform import KEY_PATTERN, environments, load_platform
from sonar_iac.projects import MOVED, RENAME_PLAN, append, file_for, find_project, free_module, moved_block, view_edits

CONFIG: Json = {
    "root": ".",
}


class RenameError(Exception):
    pass


def key_patterns(root: Path) -> dict[str, str]:
    """Each CI environment's project_key_pattern (base + its own file), as its root resolves it."""
    return {e: load_platform(root / "environments" / e).get("project_key_pattern", KEY_PATTERN) for e in environments(root)}


def rename(root: Path, old: str, new: str, patterns: dict[str, str]) -> tuple[Path, list[Path], Path]:
    """Returns (the project file, the view files changed, the moved file). Checks everything before writing
    anything, so a refused rename changes nothing; the folders' generated files follow (sonar-iac folders)."""
    for env, pattern in patterns.items():
        if not re.fullmatch(pattern, new):
            raise RenameError(f"invalid project key {new!r} in environments/{env} (pattern {pattern})")
    data = root / "data"
    try:
        p = find_project(data / "projects", old)
        if p is None:
            raise RenameError(f"no project file has key {old!r}")
        if other := find_project(data / "projects", new):
            raise RenameError(f"{new} already exists in {other.path}")
        target = file_for(p.path.parent, new)
        if target.exists():
            raise RenameError(f"{target} already exists for another project key")
        views = view_edits(data, old, new)
        module = free_module(p.path.parent, new, but=p.path)
    except ValueError as e:
        raise RenameError(str(e)) from None

    old_path, old_module = p.path, p.module
    p.attrs["key"], p.module, p.path = new, module, target
    p.write()
    if old_path != target:
        old_path.unlink()
    for f, text in views.items():
        f.write_text(text)
    moved = target.parent / MOVED
    if module != old_module:
        append(moved, moved_block(f"module.{old_module}", f"module.{module}"))
    folders.update(root)
    return target, list(views), moved


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--root", default=CONFIG["root"], help="repository root (default: %(default)s)")


def run(args: argparse.Namespace) -> None:
    root = Path(args.root)
    try:
        path, views, moved = rename(root, args.old, args.new, key_patterns(root))
    except RenameError as e:
        sys.exit(f"not renamed: {e}")
    print(f"{args.old} -> {args.new}: {path}" + "".join(f", {v}" for v in views) + f", moved block in {moved}")
    print(f"Next: plan each environment - expect {RENAME_PLAN}.")


COMMAND = Command("rename", "Change a project key in place: file, applications / portfolios, moved block", arguments, run, __doc__)
