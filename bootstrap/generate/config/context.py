"""State shared by the generator steps: the raw data, the settings, and what is written and reported."""

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from tools.lib.common import Json, load_yaml
from tools.lib.platform import PLATFORM_FILE

# Used for every key bootstrap.yaml does not set (see the comments there).
DEFAULTS = {
    "cleanup_after_days": 180,
    "project_key_pattern": r"^\S+$",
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
    # Write a GitHub binding into projects that have none but were matched to a repository by
    # key pattern (suggested_binding, bootstrap/transform/match_projects.py).
    "add_matched_bindings": False,
    "matched_binding_alm": None,  # GitHub integration key; None = the only GitHub integration
    # Projects whose standard-group permissions differ from the default template (older
    # template, manual changes): false = keep their current permissions (written per project),
    # true = give them the standard ones, so a change in the conventions (modules/defaults/variables.tf (conventions)) reaches every project.
    "follow_standard_permissions": False,
    "skip_settings": ["sonar.core.id", "sonar.core.startTime"],
}
# Folders: s<service_id> per service; the two below collect projects that need a decision.
CLEANUP = "_cleanup"  # no analysis within cleanup_after_days (or never analyzed)
CONFLICT = "_conflict"  # ambiguous GitHub match (bootstrap/transform/match_projects.py): fix it by hand
UNOWNED = "_unowned"  # no matching GitHub repository, or one without service_id
HEADER = "# Generated from SonarQube at the bootstrap - this file is the source of truth now: edit freely.\n"
# Same as modules/data projects.tf property_tag_prefixes: these tags come from the fields.
PROPERTY_TAG_PREFIXES = {"sof_code": "sof-", "service_id": "service-"}
IMPLICIT_PUBLIC = {"user", "codeviewer"}  # implicit for everyone on public projects
# What the permissions API grants (SonarQube 26.11; it also lists architectureadmin, never granted)
# and global settings only API v2 sets - as modules/stack checks (platform.tf).
PROJECT_PERMISSIONS = ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]
V2_ONLY_SETTINGS = ["sonar.multi-quality-mode.enabled"]
# Settings that belong to one instance (its URL, its OAuth app): written to the environment's overlay,
# not to the shared defaults - as are the secured settings and the GitHub integrations' details.
INSTANCE_SPECIFIC = re.compile(r"^sonar\.(core\.serverBaseURL|auth\..+)$")
PROJECT_UNLISTED = {"architectureadmin"}  # never listed on a project by permissions/groups (SonarQube 26.11)
DATA_DIRS = [f"data/{d}" for d in ("projects", "quality_gates", "quality_profiles", "applications", "portfolios")]


def platform_key(name: str) -> str:
    """The key a platform data variable is emitted under: the file, then which variable's default."""
    return f"{PLATFORM_FILE}#{name}"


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
        self.properties = properties or {}  # matched project key => {sof_code?, service_id?}
        fetched = snap["instance.json"].get("fetched_at")  # "recent" is relative to the fetch
        self.now = datetime.fromisoformat(fetched) if fetched else datetime.now(timezone.utc)
        self.files: dict[str, tuple[Any, str]] = {}  # relative path -> (data, schema path)
        self.report: dict[str, list[str]] = {}
        self.perm_sets = {name: sorted(p) for name, p in cfg["permission_set_names"].items()}
        self.creator_perms: set[str] = set()  # what the default template grants the project creator
        # The provider splits association IDs on "/": a gate / profile whose name contains one
        # cannot be associated (read fails: "Project '...' not found"). (kind, name, language) -> keys
        self.needs_rename: dict[tuple[str, str, str], list[str]] = {}
        # This instance's values (environments/main terraform.auto.tfvars.json overlay): see INSTANCE_SPECIFIC.
        self.overlay: dict[str, Json] = {}

    def note(self, section: str, line: str) -> None:
        self.report.setdefault(section, []).append(line)

    def emit(self, path: str, data: Any, schema: str) -> None:
        """A data file: YAML with its schema; a platform_key gets data as that variable's default."""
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
        for name, p in self.perm_sets.items():
            if p == perms:
                return name
        name = "set-" + "-".join(perms)
        self.perm_sets[name] = perms
        return name



def load_settings(path: str | None) -> Json:
    """DEFAULTS, overridden by the keys the settings file sets (its github: section is ignored here)."""
    return DEFAULTS | (load_yaml(Path(path)) if path and Path(path).exists() else {})
