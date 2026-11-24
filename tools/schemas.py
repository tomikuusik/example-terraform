"""Generate JSON Schemas (schemas/*.schema.json) and the GitHub issue form dropdowns
from the platform data (modules/defaults/) and data/, so editors autocomplete only values that really exist.

  uv run python -m tools.schemas           # (re)write the files
  uv run python -m tools.schemas --check   # exit 1 if any generated file is stale (CI / pre-commit)
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

from tools.candidates import EXEMPT
from tools.issue_to_project import KEEP
from tools.lib.common import Json, load_yaml
from tools.lib.platform import PLATFORM_FILE, load_default
from tools.lib.projects import folder_files

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG: Json = {
    "platform_file": PLATFORM_FILE,
    "data_dir": "data",  # quality_gates/, quality_profiles/, applications/, portfolios/, projects/
    "schemas_dir": "schemas",
    "issue_form": ".github/ISSUE_TEMPLATE/sonarqube-project.yml",
}
# Languages accepted by sonarqube_qualityprofile (provider docs).
# Suggestions only: the languages an instance has depend on its edition and plugins.
LANGUAGES = ["cs", "css", "flex", "go", "java", "js", "jsp", "kotlin", "php", "py", "ruby", "scala", "ts", "vbnet", "web", "xml"]
# Default; the conventions' project_key_pattern overrides it (same default as the modules).
KEY_PATTERN = "^\\S+$"
# draft-07: best supported by IntelliJ and the VS Code YAML extension.
SCHEMA_BASE = "http://json-schema.org/draft-07/schema#"


def collect(platform_file: Path, data_dir: Path) -> Json:
    conv = load_default(platform_file, "conventions")
    profiles = {
        d.name: sorted(p.stem for p in d.glob("*.yaml"))
        for d in sorted((data_dir / "quality_profiles").iterdir())
        if d.is_dir()
    }
    return {
        "key_pattern": conv.get("project_key_pattern", KEY_PATTERN),
        "permission_sets": sorted(conv.get("permission_sets", {})),
        "standard_groups": sorted(conv.get("standard_groups", {})),
        "gates": sorted(p.stem for p in (data_dir / "quality_gates").glob("*.yaml")),
        "profiles": profiles,
        "folders": folder_paths(data_dir / "projects"),
        "alm": sorted(load_default(platform_file, "alm")),
        "applications": sorted(
            [p.stem for p in (data_dir / "applications").glob("*.yaml")]
            + [key for f in folder_files(data_dir / "projects", "_application.yml") if (key := (load_yaml(f) or {}).get("key"))]
        ),
    }


def folder_paths(projects_dir: Path) -> list[str]:
    """Every folder path a request may put a project in; _cleanup / _conflict / _unowned (and what is
    below them) are triage folders."""
    paths = (d.relative_to(projects_dir) for d in projects_dir.rglob("*") if d.is_dir())
    return sorted(p.as_posix() for p in paths if not p.parts[0].startswith("_") and not any(part.startswith(".") for part in p.parts))


# What modules/data reads (quality.tf, folders.tf, projects.tf, views.tf); any other file there is silently ignored by OpenTofu.
READ = re.compile(r"projects/[^/]+(/[^/]+)*/([^/]+\.yaml|_defaults\.yml|_application\.yml|_portfolio\.yml)"
                  r"|(applications|portfolios|quality_gates)/[^/]+\.yaml|quality_profiles/[^/]+/[^/]+\.yaml")


def unread(data_dir: Path) -> list[Path]:
    """Files under data/ that OpenTofu does not read (dotfiles like .gitkeep aside)."""
    return sorted(
        f for f in data_dir.rglob("*")
        if f.is_file() and not f.name.startswith(".") and not READ.fullmatch(f.relative_to(data_dir).as_posix())
    )


MULTI_SETTINGS: Json = {
    "type": "object", "description": "Multi-value settings, key => list of values (e.g. sonar.exclusions)",
    "additionalProperties": {"type": "array", "items": {"type": "string"}},
}
FIELD_SETTINGS: Json = {
    "type": "object", "description": "Field-set settings, key => list of {field: value} (e.g. sonar.issue.ignore.multicriteria)",
    "additionalProperties": {"type": "array", "items": {"type": "object", "additionalProperties": {"type": "string"}}},
}
NEW_CODE_PERIOD = {
    "type": "object",
    "additionalProperties": False,
    "required": ["type"],
    "properties": {
        "type": {"enum": ["PREVIOUS_VERSION", "NUMBER_OF_DAYS", "REFERENCE_BRANCH", "SPECIFIC_ANALYSIS"]},
        "value": {"type": "string", "description": "NUMBER_OF_DAYS: days; REFERENCE_BRANCH: branch; SPECIFIC_ANALYSIS: analysis UUID"},
    },
}


def editors() -> Json:
    return obj(
        {"groups": {"type": "array", "items": {"type": "string"}, "uniqueItems": True},
         "users": {"type": "array", "items": {"type": "string"}, "uniqueItems": True}},
        description="Groups / users that may edit this profile's rules (in the UI) besides admins",
    )


def obj(properties: Json, required: list[str] | None = None, **extra: Any) -> Json:
    out = {"type": "object", "additionalProperties": False, "properties": properties}
    if required:
        out["required"] = required
    return out | extra


# SonarQube types a link by its lower-cased name and refuses to delete these types, so the apply would fail.
# JSON Schema has no case-insensitive flag: one [Xx] class per letter.
BUILT_IN_LINK_TYPES = ("homepage", "ci", "issue", "scm", "scm_dev")
BUILT_IN_LINKS = "^(?:" + "|".join("".join(f"[{c.upper()}{c}]" if c.isalpha() else c for c in t) for t in BUILT_IN_LINK_TYPES) + ")$"


def project_properties(d: Json) -> Json:
    perm_set = {"enum": d["permission_sets"], "description": "Permission set from modules/defaults/variables.tf (conventions)"}
    return {
        "visibility": {"enum": ["public", "private"]},
        "quality_gate": {"enum": d["gates"], "description": "Slug = file name in data/quality_gates/"},
        "quality_profiles": obj(
            {lang: {"enum": slugs} for lang, slugs in d["profiles"].items()},
            description="language: profile slug (file name in data/quality_profiles/<language>/)",
        ),
        "tags": {"type": "array", "items": {"type": "string", "pattern": "^[a-zA-Z0-9._+#-]+$"}, "uniqueItems": True},
        "group_roles": {
            "type": "object",
            "description": "SonarQube group => permission set",
            "propertyNames": {"examples": d["standard_groups"]},
            "additionalProperties": perm_set,
        },
        "user_roles": {"type": "object", "description": "login => permission set; lower-case logins only (the provider cannot read others back)",
                       "propertyNames": {"pattern": "^[^A-Z]+$"}, "additionalProperties": perm_set},
        "exclude_standard_groups": {"type": "array", "items": {"enum": d["standard_groups"]}, "uniqueItems": True},
        "settings": {
            "type": "object",
            "description": "Single-value project settings, sonar.* => string",
            "propertyNames": {"pattern": "^sonar\\."},
            "additionalProperties": {"type": "string"},
        },
        "multi_settings": MULTI_SETTINGS | {"propertyNames": {"pattern": "^sonar\\."}},
        "field_settings": FIELD_SETTINGS | {"propertyNames": {"pattern": "^sonar\\."}},
        "links": {"type": "object", "description": "Project links: name => URL; not the built-in types (set by the scanner, sonar.links.*)",
                  "propertyNames": {"not": {"pattern": BUILT_IN_LINKS}}, "additionalProperties": {"type": "string", "format": "uri"}},
        "main_branch": {"type": "string", "minLength": 1, "description": "Name of the main branch (renames it)"},
        "new_code_period": NEW_CODE_PERIOD,
        "binding": obj(
            {
                "alm": {"enum": d["alm"], "description": "GitHub integration = key in modules/defaults/variables.tf (alm)"},
                "repository": {"type": "string", "pattern": "^[^/]+/[^/]+$", "description": "org/repo"},
                "monorepo": {"type": "boolean"},
                "summary_comment_enabled": {"type": "boolean"},
            },
            ["alm", "repository"],
            description="GitHub repository binding (Developer edition+; the apply fails on Community Build)",
        ),
    }


def build_schemas(d: Json) -> dict[str, Json]:
    exempt = {"type": "string", "pattern": f"^{EXEMPT.pattern}$", "description": "Not a cleanup candidate until then: '<reason> until <YYYY-MM-DD>'"}
    head = lambda title: {"$schema": SCHEMA_BASE, "title": title}  # noqa: E731
    project = head("SonarQube project (data/projects/<folder path>/<KEY>.yaml)") | obj(
        {
            "key": {"type": "string", "pattern": d["key_pattern"], "description": "e.g. my-org:my-repo; file name = key with ':' -> '_' (+ __2, __3 if two keys give the same name)"},
            "name": {"type": "string", "minLength": 1, "description": "Display name, set at creation; later changes are ignored (rename in the UI)"},
            "sof_code": {"type": "string", "minLength": 1, "description": "From GitHub; applied as tag sof-<value>"},
            "service_id": {"type": "string", "minLength": 1, "description": "From GitHub; applied as tag service-<value>"},
            "cleanup_exempt": exempt,
            **project_properties(d),
        },
        ["key", "name"],
    )
    # Folders are not a project field (the file's place is its folder); listed here for tools/issue_to_project.py.
    project["definitions"] = {"folder": {"enum": d["folders"]}}
    folder_defaults = head("Folder defaults (data/projects/<folder path>/_defaults.yml): inherited by every project below") | obj(project_properties(d))
    view_key = {"type": "string", "minLength": 1, "description": "SonarQube key, unique among projects, applications and portfolios"}
    folder_application = head("Folder application (data/projects/<folder path>/_application.yml): the projects below - Developer edition+") | obj(
        {
            "key": view_key,
            "name": {"type": "string", "minLength": 1},
            "description": {"type": "string"},
            "visibility": {"enum": ["public", "private"]},
            "tags": {"type": "array", "items": {"type": "string"}, "uniqueItems": True},
        },
        ["key", "name"],
    )
    folder_portfolio = head("Folder portfolio (data/projects/<folder path>/_portfolio.yml): the folder applications below, and the projects below in none of them - Enterprise edition+") | obj(
        {
            "key": view_key,
            "name": {"type": "string", "minLength": 1},
            "description": {"type": "string"},
            "visibility": {"enum": ["public", "private"]},
        },
        ["key", "name", "description"],
    )
    gate = head("Quality gate (data/quality_gates/<slug>.yaml)") | obj(
        {
            "name": {"type": "string", "maxLength": 100},
            "is_default": {"type": "boolean", "description": "At most one gate may be the default (none: the built-in default stays)"},
            "conditions": {
                "type": "array",
                "items": obj(
                    {
                        "metric": {"type": "string", "description": "Metric key, e.g. new_coverage"},
                        "op": {"enum": ["LT", "GT"], "description": "Use GT for rating metrics (A=1 ... D=4)"},
                        "threshold": {"type": "string"},
                    },
                    ["metric", "op", "threshold"],
                ),
            },
            "cleanup_exempt": exempt,
        },
        ["name", "is_default"],
    )
    profile = head("Quality profile (data/quality_profiles/<language>/<slug>.yaml)") | obj(
        {
            "name": {"type": "string", "maxLength": 100, "description": "Rename in the UI first, then here"},
            "language": {"type": "string", "pattern": "^[a-z0-9]+$", "examples": LANGUAGES, "description": "Language key = the folder name"},
            "parent": {"type": "string", "description": "Built-in or managed profile to inherit rules from, e.g. 'Sonar way'; set at creation, rules are then tuned in the UI"},
            "is_default": {"type": "boolean", "description": "Set at creation; later, move the default in the UI"},
            "editors": editors(),
            "cleanup_exempt": exempt,
        },
        ["name", "language", "is_default"],
    )
    project_list = {"type": "array", "uniqueItems": True, "items": {"type": "string", "pattern": d["key_pattern"]}}
    application = head("Application (data/applications/<key>.yaml) - Developer edition+") | obj(
        {
            "name": {"type": "string", "minLength": 1},
            "description": {"type": "string"},
            "visibility": {"enum": ["public", "private"]},
            "tags": {"type": "array", "items": {"type": "string"}, "uniqueItems": True},
            "projects": project_list,
        },
        ["name"],
    )
    portfolio = head("Portfolio (data/portfolios/<key>.yaml) - Enterprise edition+") | obj(
        {
            "name": {"type": "string", "minLength": 1},
            "description": {"type": "string"},
            "visibility": {"enum": ["public", "private"]},
            "selection_mode": {"enum": ["NONE", "MANUAL", "TAGS", "REGEXP", "REST"]},
            "regexp": {"type": "string"},
            "tags": {"type": "array", "items": {"type": "string"}, "uniqueItems": True},
            "projects": project_list,
            "applications": {"type": "array", "uniqueItems": True, "items": {"enum": d["applications"]}},
        },
        ["name", "description"],
    )
    return {
        "project.schema.json": project,
        "folder_defaults.schema.json": folder_defaults,
        "folder_application.schema.json": folder_application,
        "folder_portfolio.schema.json": folder_portfolio,
        "quality_gate.schema.json": gate,
        "quality_profile.schema.json": profile,
        "application.schema.json": application,
        "portfolio.schema.json": portfolio,
    }


def build_issue_form(d: Json) -> str:
    def dropdown(id_: str, label: str, options: list[str], required: bool = False, description: str = "") -> Json:
        return {
            "type": "dropdown",
            "id": id_,
            "attributes": {"label": label, "description": description, "options": options},
            "validations": {"required": required},
        }

    def text(id_: str, label: str, description: str, kind: str = "input", required: bool = False) -> Json:
        return {
            "type": kind,
            "id": id_,
            "attributes": {"label": label, "description": description},
            "validations": {"required": required},
        }

    form = {
        "name": "SonarQube project request",
        "description": "Create, update, rename or delete a SonarQube project. A maintainer approves with the label 'approved-request', which opens a PR.",
        "title": "[SonarQube] <KEY>",
        "labels": ["sonarqube-request"],
        "body": [
            dropdown("action", "Action", ["create", "update", "rename", "delete"], True,
                     "delete stops managing the project (it stays in SonarQube); rename keeps its history"),
            dropdown("folder", "Folder", d["folders"], True, "rename / delete: the folder the project is in now"),
            text("key", "Project key", "<org>:<repo_name>, e.g. my-org:my-repo", required=True),
            text("new_key", "New project key", "rename only"),
            text("name", "Project name", "Display name; create only (later, rename in the SonarQube UI)"),
            text("sof_code", "SOF code", "Empty = keep on update"),
            text("service_id", "Service ID", "Empty = keep on update"),
            dropdown("quality_gate", "Quality gate", [KEEP, *d["gates"]]),
            *[dropdown(f"profile_{lang}", f"Quality profile ({lang})", [KEEP, *slugs]) for lang, slugs in d["profiles"].items()],
            text("tags", "Tags", "Comma-separated, e.g. pci, billing"),
            text(
                "group_roles",
                "Group permissions",
                f"One per line: <group>: <permission set>. Sets: {', '.join(d['permission_sets'])}",
                kind="textarea",
            ),
            text("justification", "Why?", "Context for the reviewer", kind="textarea"),
        ],
    }
    header = "# GENERATED by tools/schemas.py from modules/defaults/ and data/ - do not edit by hand.\n"
    return header + yaml.safe_dump(form, sort_keys=False, allow_unicode=True, width=200)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="do not write; exit 1 if anything is out of date")
    p.add_argument("--platform-file", default=CONFIG["platform_file"])
    p.add_argument("--data-dir", default=CONFIG["data_dir"])
    p.add_argument("--schemas-dir", default=CONFIG["schemas_dir"])
    p.add_argument("--issue-form", default=CONFIG["issue_form"])
    args = p.parse_args()
    if ignored := unread(Path(args.data_dir)):
        for f in ignored:
            print(f"ignored by OpenTofu: {f} - data/projects/<folder path>/<KEY>.yaml, _defaults.yml, _application.yml, _portfolio.yml, "
                  "data/<kind>/<slug>.yaml", file=sys.stderr)
        sys.exit(1)
    d = collect(Path(args.platform_file), Path(args.data_dir))
    outputs = {Path(args.schemas_dir) / n: json.dumps(s, indent=2) + "\n" for n, s in build_schemas(d).items()}
    outputs[Path(args.issue_form)] = build_issue_form(d)

    stale = [path for path, content in outputs.items() if not path.exists() or path.read_text() != content]
    if args.check:
        for path in stale:
            print(f"stale: {path} - run `mise run schemas` and commit the result", file=sys.stderr)
        sys.exit(1 if stale else 0)
    for path in stale:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(outputs[path])
        print(f"wrote {path}")
    if not stale:
        print("all generated files up to date")


if __name__ == "__main__":
    main()
