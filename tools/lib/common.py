"""Helpers for every tool: decoded JSON / YAML, YAML in and out, report history."""

import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

Json = dict[str, Any]  # a decoded JSON / YAML object
RUN_STAMP = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")


def keep_history(path: Path) -> Path:
    """Copy a just-written report to <its folder>/history/<run time>/: the reports are
    overwritten on every run, the history keeps each run for a later audit."""
    dest = Path(path).parent / "history" / RUN_STAMP
    dest.mkdir(parents=True, exist_ok=True)
    return Path(shutil.copy2(path, dest / Path(path).name))


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(Path(path).read_text()) or {}


def dump_yaml(data: Any, schema: str | None = None, header: str = "") -> str:
    """YAML text with an optional header and a yaml-language-server schema line."""
    schema_line = f"# yaml-language-server: $schema={schema}\n" if schema else ""
    return header + schema_line + yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
