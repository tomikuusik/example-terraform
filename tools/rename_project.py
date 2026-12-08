"""Change a project's key without replacing the project: the key in its file, the file name,
the applications / portfolios that list it, and a `moved` block so the plan renames the project
in place (the module instance is keyed by the project key).

  mise run project:rename -- OLD_KEY NEW_KEY

The new key must match `project_key_pattern` of every environment CI applies (data/projects goes to each).
Comments and layout of the edited files are kept: only the key lines change. Apply, then the
moved block may be deleted.
"""

import argparse
import re
import sys
from pathlib import Path

import yaml

from tools.lib.common import Json
from tools.lib.platform import KEY_PATTERN, environments, load_platform
from tools.lib.projects import RENAME_PLAN, append, find_project, moved_block, scalar, view_edits

CONFIG: Json = {
    "data": "data",
    "moved": "modules/stack/moved.tf",
    "root": ".",
}


class RenameError(Exception):
    pass


def key_patterns(root: Path) -> dict[str, str]:
    """Each CI environment's project_key_pattern (base + its own file), as its root resolves it."""
    return {e: load_platform(root / "environments" / e).get("project_key_pattern", KEY_PATTERN) for e in environments(root)}


def rename(data: Path, old: str, new: str, patterns: dict[str, str]) -> tuple[Path, list[Path], str]:
    """Returns (the project file, the view files changed, the moved block). Checks everything
    before writing anything, so a refused rename changes nothing."""
    for env, pattern in patterns.items():
        if not re.fullmatch(pattern, new):
            raise RenameError(f"invalid project key {new!r} in environments/{env} (pattern {pattern})")
    projects = data / "projects"
    path = find_project(projects, old)
    if path is None:
        raise RenameError(f"no project file has key {old!r}")
    if other := find_project(projects, new):
        raise RenameError(f"{new} already exists in {other}")
    target = path.parent / f"{new.replace(':', '_')}.yaml"
    if target.resolve().parent != path.resolve().parent:
        raise RenameError(f"project key {new!r} would write outside {path.parent}")
    if target.exists():
        raise RenameError(f"{target} already exists for another project key")
    text, n = re.subn(r"^key:.*$", f"key: {scalar(new)}", path.read_text(), count=1, flags=re.M)
    if n != 1 or yaml.safe_load(text).get("key") != new:
        raise RenameError(f"{path}: no top-level `key:` line to change")
    try:
        views = view_edits(data, old, new)
    except ValueError as e:
        raise RenameError(str(e)) from None

    target.write_text(text)
    path.unlink()
    for f, view_text in views.items():
        f.write_text(view_text)
    return target, list(views), moved_block(old, new)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("old")
    p.add_argument("new")
    for name in ("data", "moved", "root"):
        p.add_argument(f"--{name}", default=CONFIG[name], help="default: %(default)s")
    args = p.parse_args()

    try:
        path, views, block = rename(Path(args.data), args.old, args.new, key_patterns(Path(args.root)))
    except RenameError as e:
        sys.exit(f"not renamed: {e}")
    moved = Path(args.moved)
    append(moved, block)
    print(f"{args.old} -> {args.new}: {path}" + "".join(f", {v}" for v in views) + f", moved block in {moved}")
    print(f"Next: mise run schemas, then plan each environment - expect {RENAME_PLAN}.")


if __name__ == "__main__":
    main()
