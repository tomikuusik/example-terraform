"""State shared by the generator steps: the raw data, the settings, and what is written and reported."""

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from tools.lib.common import Json, load_yaml

DEFAULTS = {
    "cleanup_after_days": 180,
    "project_key_pattern": r"^[A-Za-z0-9_.:-]+$",
    "permission_set_names": {
        "admin": ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"],
        "developer": ["codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"],
        "reader": ["codeviewer", "user"],
        "scanner": ["codeviewer", "scan", "user"],
    },
    "ignore_groups": ["Anyone"],
    "standard_tags": [],
    "factor_team_defaults": True,
    "min_projects_for_team_defaults": 2,
    "manage_alm": False,
    "add_matched_bindings": False,
    "matched_binding_alm": None,
    "follow_standard_permissions": False,
    "skip_settings": ["sonar.core.id", "sonar.core.startTime"],
}
CLEANUP = "_cleanup"
CONFLICT = "_conflict"
UNOWNED = "_unowned"
PROPERTY_TAG_PREFIXES = {"sof_code": "sof-", "service_id": "service-"}
IMPLICIT_PUBLIC = {"user", "codeviewer"}
# SonarQube 26.11 also lists architectureadmin, but its permissions API never grants it
PROJECT_PERMISSIONS = ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]
V2_ONLY_SETTINGS = ["sonar.multi-quality-mode.enabled"]
PROJECT_UNLISTED = {"architectureadmin"}


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "unnamed"



def webhook(w: Json) -> str:
    """Report line: the host only - a webhook URL may carry credentials or tokens."""
    return f"webhook '{w['name']}' -> {urlsplit(w.get('url', '')).hostname or '?'}" + (" (has a secret)" if w.get("hasSecret") else "")



def clean_folder(name: str) -> str:
    return re.sub(r"[^a-z0-9_]", "_", name.lower())



class Converter:
    def __init__(self, snap: Json, cfg: Json, properties: Json | None = None):
        self.snap, self.cfg = snap, cfg
        self.properties = properties or {}
        fetched = snap["instance.json"].get("fetched_at")
        self.now = datetime.fromisoformat(fetched) if fetched else datetime.now(timezone.utc)
        self.files: dict[str, tuple[Any, str]] = {}
        self.report: dict[str, list[str]] = {}
        self.perm_sets = {name: sorted(p) for name, p in cfg["permission_set_names"].items()}
        self.creator_perms: set[str] = set()
        # the provider splits association IDs on "/": a gate / profile named with one cannot be associated
        self.needs_rename: dict[tuple[str, str, str], list[str]] = {}
        self.tfvars: Json = {}  # the platform data (environments/base.tfvars.json)
        # Staged onboarding (SQ-83): what is on disk already, what this run adds (None: all), and whether it rewrites
        self.onboarded: dict[str, tuple[str, str]] = {}  # key => (folder, module name)
        self.onboard: set[str] | None = None  # team folders and project keys
        self.force = True

    def note(self, section: str, line: str) -> None:
        self.report.setdefault(section, []).append(line)

    def emit(self, path: str, data: Any, schema: str) -> None:
        """A data file: YAML with its schema."""
        depth = "../" * path.count("/")
        self.files[path] = (data, f"{depth}schemas/{schema}.schema.json")

    def free(self, base: str, sep: str) -> str:
        """base, else base<sep>2, base<sep>3 ... - the first path not emitted yet."""
        path, n = f"{base}.yaml", 1
        while path in self.files:
            n += 1
            path = f"{base}{sep}{n}.yaml"
        return path

    def set_name(self, perms: Any) -> str:
        perms = sorted(set(perms) & set(PROJECT_PERMISSIONS))  # architectureadmin: listed, never granted
        if not perms:
            raise ValueError("a permission set needs a permission SonarQube grants")
        for name, p in self.perm_sets.items():
            if p == perms:
                return name
        name = "set-" + "-".join(perms)
        self.perm_sets[name] = perms
        return name



def load_settings(path: str | None) -> Json:
    """DEFAULTS, overridden by the keys the settings file sets (its github: section is ignored here)."""
    return DEFAULTS | (load_yaml(Path(path)) if path and Path(path).exists() else {})
