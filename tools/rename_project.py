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

from tools.issue_to_project import find_project
from tools.lib.common import Json, load_yaml

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG: Json = {
    "data": ".",  # repository root: projects/, config/
    "moved": "environments/main/moved.tf",
    "schema": "schemas/project.schema.json",  # its key pattern (from config/conventions.yaml)
}
ADDRESS = "module.project_factory.module.project[{}]"
VIEWS = ("config/applications", "config/portfolios")


class RenameError(Exception):
    pass


def scalar(value: str) -> str:
    """value as a YAML scalar (quoted when YAML needs it)."""
    return yaml.safe_dump(value, allow_unicode=True).removesuffix("\n...\n").strip()


def rename(data: Path, old: str, new: str, key_pattern: str) -> tuple[Path, list[Path], str]:
    """Returns (the project file, the view files changed, the moved block)."""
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
    target.write_text(text)
    path.unlink()

    views = []
    for f in sorted(p for d in VIEWS for p in (data / d).glob("*.yaml")):
        if old not in (load_yaml(f).get("projects") or []):
            continue
        item = re.compile(rf"^(\s*-\s*)(['\"]?){re.escape(old)}\2\s*$", re.M)
        changed = item.sub(lambda m: m[1] + scalar(new), f.read_text())
        if old in (yaml.safe_load(changed).get("projects") or []):
            raise RenameError(f"{f}: could not change {old} in projects: (flow style?) - edit it by hand")
        f.write_text(changed)
        views.append(f)
    block = f"moved {{\n  from = {ADDRESS.format(json.dumps(old))}\n  to   = {ADDRESS.format(json.dumps(new))}\n}}\n"
    return target, views, block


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
    old_text = moved.read_text() if moved.exists() else ""
    moved.write_text(old_text + ("\n" if old_text else "") + f"# renamed by tools/rename_project.py: {args.old} -> {args.new}\n" + block)
    print(f"{args.old} -> {args.new}: {path}" + "".join(f", {v}" for v in views) + f", moved block in {moved}")
    print("Next: mise run schemas, then plan - expect an in-place update of the project, no destroy.")


if __name__ == "__main__":
    main()
