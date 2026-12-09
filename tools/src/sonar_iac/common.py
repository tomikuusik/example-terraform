"""Helpers for every tool: decoded JSON / YAML, YAML in and out, report history."""

import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

Json = dict[str, Any]


def keep_history(path: Path, *more: Path) -> Path:
    """Copy just-written reports to <their folder>/history/<run time>/ (one time for all, so one run's reports stay
    together): the reports are overwritten on every run, the history keeps each run for a later audit. The first copy."""
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    copies = []
    for p in (path, *more):
        dest = Path(p).parent / "history" / stamp
        dest.mkdir(parents=True, exist_ok=True)
        copies.append(Path(shutil.copy2(p, dest / Path(p).name)))
    return copies[0]


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(Path(path).read_text()) or {}
