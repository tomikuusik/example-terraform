"""Change a project's key without replacing the project: the key in its file, the file name,
the applications / portfolios that list it, and a `moved` block so the plan renames the project
in place (the module instance is keyed by the project key).

  mise run project:rename -- OLD_KEY NEW_KEY

Comments and layout of the edited files are kept: only the key lines change. Apply, then the
moved block may be deleted.
"""

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

from tools.lib.common import Json
from tools.lib.projects import append, find_project, moved_block, scalar, view_edits

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG: Json = {
    "data": "data",  # projects/, applications/, portfolios/
    "moved": "modules/stack/moved.tf",
    "schema": "schemas/project.schema.json",  # its key pattern (from modules/defaults/variables.tf (conventions))
}


class RenameError(Exception):
    pass


def rename(data: Path, old: str, new: str, key_pattern: str) -> tuple[Path, list[Path], str]:
    """Returns (the project file, the view files changed, the moved block). Checks everything
    before writing anything, so a refused rename changes nothing."""
    if not re.fullmatch(key_pattern, new):
        raise RenameError(f"invalid project key {new!r} (pattern {key_pattern})")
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
    for name in ("data", "moved", "schema"):
        p.add_argument(f"--{name}", default=CONFIG[name], help="default: %(default)s")
    args = p.parse_args()

    key_pattern = json.loads(Path(args.schema).read_text())["properties"]["key"]["pattern"]
    try:
        path, views, block = rename(Path(args.data), args.old, args.new, key_pattern)
    except RenameError as e:
        sys.exit(f"not renamed: {e}")
    moved = Path(args.moved)
    append(moved, f"renamed by tools/rename_project.py: {args.old} -> {args.new}", block)
    print(f"{args.old} -> {args.new}: {path}" + "".join(f", {v}" for v in views) + f", moved block in {moved}")
    print("Next: mise run schemas, then plan - expect an in-place update of the project, no destroy.")


if __name__ == "__main__":
    main()
