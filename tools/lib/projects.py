"""Project files: find one by key, the folder defaults it inherits, the applications / portfolios
that list it, state blocks."""

import json
import re
from pathlib import Path
from typing import Any

import yaml

from tools.lib.common import Json, load_yaml

ADDRESS = "module.project[{}]"  # in modules/stack, keyed by project key
VIEWS = ("applications", "portfolios")  # in the data folder
FOLDER_FILES = ("_defaults.yml", "_application.yml", "_portfolio.yml")


def project_files(root: Path) -> list[Path]:
    """<folder path>/<KEY>.yaml under a project root, at any depth (like modules/data)."""
    return sorted(root.glob("*/**/*.yaml"))


def folder_files(root: Path, name: str) -> list[Path]:
    """Every <folder path>/<name> (one of FOLDER_FILES) under a project root."""
    return sorted(root.glob(f"*/**/{name}"))


def folder_defaults(roots: list[Path], folder: Path) -> list[Json]:
    """The _defaults.yml of each folder from the top down to `folder` (relative to a root), outermost
    first; the roots share folder paths (like modules/data)."""
    lineage = [Path(*folder.parts[:depth]) for depth in range(1, len(folder.parts) + 1)]
    return [load_yaml(f) or {} for path in lineage for root in roots if (f := root / path / "_defaults.yml").exists()]


def last_set(layers: list[Json], field: str) -> Any:
    """The value of the last layer that sets `field` (an explicit null too), like merge() in modules/data."""
    return next((layer[field] for layer in reversed(layers) if field in layer), None)


def scalar(value: str) -> str:
    """value as a YAML scalar (quoted when YAML needs it)."""
    return yaml.safe_dump(value, allow_unicode=True).removesuffix("\n...\n").strip()


def find_project(projects_dir: Path, key: str) -> Path | None:
    for path in project_files(projects_dir):
        if (yaml.safe_load(path.read_text()) or {}).get("key") == key:
            return path
    return None


def view_edits(data: Path, old: str, new: str | None) -> dict[Path, str]:
    """New text of every application / portfolio listing `old` in `projects:`: the item renamed
    to `new`, or removed when new is None. Nothing is written; ValueError if a list cannot be edited."""
    out = {}
    for f in sorted(p for d in VIEWS for p in (data / d).glob("*.yaml")):
        if old not in (load_yaml(f).get("projects") or []):
            continue
        item = re.compile(rf"^(\s*-\s*)(['\"]?){re.escape(old)}\2(?=\s|$)[ \t]*\n?", re.M)
        text = item.sub(lambda m: "" if new is None else m[1] + scalar(new) + "\n", f.read_text())
        if old in (yaml.safe_load(text).get("projects") or []):
            raise ValueError(f"{f}: could not change {old} in projects: (flow style?) - edit it by hand")
        out[f] = text
    return out


def delete(data: Path, path: Path, key: str) -> str:
    """Delete a project file and its key in applications / portfolios; returns the `state rm` the
    environments need before the apply. ValueError (nothing written) if a view cannot be edited."""
    views = view_edits(data, key, None)
    path.unlink()
    for f, text in views.items():
        f.write_text(text)
    return state_rm(key)


def moved_block(old: str, new: str) -> str:
    return f"moved {{\n  from = {ADDRESS.format(json.dumps(old))}\n  to   = {ADDRESS.format(json.dumps(new))}\n}}\n"


def state_rm(key: str) -> str:
    """OpenTofu cannot `removed {}` one for_each instance of a module: stop managing it by hand."""
    return f"tofu -chdir=environments/<env> state rm 'module.stack.{ADDRESS.format(json.dumps(key))}'"


def append(path: Path, comment: str, block: str) -> None:
    """Append a moved block. Earlier blocks moving away from its target (a rename back) are dropped:
    that address is in the configuration again, and OpenTofu refuses the plan ("Moved object still exists").
    Earlier blocks moving to its target are chained through its source (A -> B, C -> B becomes A -> C,
    C -> B): two blocks with one target are "Ambiguous move statements"."""
    old = path.read_text() if path.exists() else ""
    to = re.search(r"^  to   = (.+)$", block, re.M)
    frm = re.search(r"^  from = (.+)$", block, re.M)
    if to and frm:
        old = re.sub(rf"(?:^# [^\n]*\n)?^moved {{\n  from = {re.escape(to[1])}\n  to   = [^\n]+\n}}\n\n?", "", old, flags=re.M)
        old = re.sub(rf"^(  to   = ){re.escape(to[1])}$", lambda m: m[1] + frm[1], old, flags=re.M)
        old = old.strip("\n") + "\n" if old.strip() else ""
    path.write_text(old + ("\n" if old else "") + f"# {comment}\n" + block)
