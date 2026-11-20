"""Generate JSON Schemas (schemas/*.schema.json) and the GitHub issue form dropdowns
from config/ and projects/, so editors autocomplete only values that really exist.

  uv run python -m tools.schemas           # (re)write the files
  uv run python -m tools.schemas --check   # exit 1 if any generated file is stale (CI / pre-commit)
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

from tools.lib.common import Json, load_yaml

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG: Json = {
    "config_dir": "config",
    "projects_dir": "projects",
    "schemas_dir": "schemas",
    "issue_form": ".github/ISSUE_TEMPLATE/sonarqube-project.yml",
}
# Project-level permissions SonarQube Community Build accepts.
PROJECT_PERMISSIONS = ["admin", "architectureadmin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]
# Languages accepted by sonarqube_qualityprofile (provider docs).
LANGUAGES = ["cs", "css", "flex", "go", "java", "js", "jsp", "kotlin", "php", "py", "ruby", "scala", "ts", "vbnet", "web", "xml"]
# Default; config/conventions.yaml project_key_pattern overrides it (same default as the modules).
KEY_PATTERN = "^\\S+$"
# draft-07: best supported by IntelliJ and the VS Code YAML extension.
SCHEMA_BASE = "http://json-schema.org/draft-07/schema#"


def collect(config_dir: Path, projects_dir: Path) -> Json:
    conv = load_yaml(config_dir / "conventions.yaml")
    profiles = {
        d.name: sorted(p.stem for p in d.glob("*.yaml"))
        for d in sorted((config_dir / "quality_profiles").iterdir())
        if d.is_dir()
    }
    return {
        "key_pattern": conv.get("project_key_pattern", KEY_PATTERN),
        "permission_sets": sorted(conv.get("permission_sets", {})),
        "standard_groups": sorted(conv.get("standard_groups", {})),
        "gates": sorted(p.stem for p in (config_dir / "quality_gates").glob("*.yaml")),
        "profiles": profiles,
        # _cleanup / _conflict / _unowned are triage folders, not teams a request may pick
        "teams": sorted(d.name for d in projects_dir.iterdir() if d.is_dir() and not d.name.startswith("_")),
        "alm": sorted(p.stem for p in (config_dir / "alm").glob("*.yaml")),
        "applications": sorted(p.stem for p in (config_dir / "applications").glob("*.yaml")),
    }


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
SEVERITIES = ["INFO", "MINOR", "MAJOR", "CRITICAL", "BLOCKER"]


def editors() -> Json:
    return obj(
        {"groups": {"type": "array", "items": {"type": "string"}, "uniqueItems": True},
         "users": {"type": "array", "items": {"type": "string"}, "uniqueItems": True}},
        description="Groups / users that may edit this besides admins",
    )


def obj(properties: Json, required: list[str] | None = None, **extra: Any) -> Json:
    out = {"type": "object", "additionalProperties": False, "properties": properties}
    if required:
        out["required"] = required
    return out | extra


def project_properties(d: Json) -> Json:
    perm_set = {"enum": d["permission_sets"], "description": "Permission set from config/conventions.yaml"}
    return {
        "visibility": {"enum": ["public", "private"]},
        "quality_gate": {"enum": d["gates"], "description": "Slug = file name in config/quality_gates/"},
        "quality_profiles": obj(
            {lang: {"enum": slugs} for lang, slugs in d["profiles"].items()},
            description="language: profile slug (file name in config/quality_profiles/<language>/)",
        ),
        "tags": {"type": "array", "items": {"type": "string", "pattern": "^[a-zA-Z0-9._+#-]+$"}, "uniqueItems": True},
        "group_roles": {
            "type": "object",
            "description": "SonarQube group => permission set",
            "propertyNames": {"examples": d["standard_groups"]},
            "additionalProperties": perm_set,
        },
        "user_roles": {"type": "object", "description": "login => permission set", "additionalProperties": perm_set},
        "exclude_standard_groups": {"type": "array", "items": {"enum": d["standard_groups"]}, "uniqueItems": True},
        "settings": {
            "type": "object",
            "description": "Single-value project settings, sonar.* => string",
            "propertyNames": {"pattern": "^sonar\\."},
            "additionalProperties": {"type": "string"},
        },
        "multi_settings": MULTI_SETTINGS | {"propertyNames": {"pattern": "^sonar\\."}},
        "field_settings": FIELD_SETTINGS | {"propertyNames": {"pattern": "^sonar\\."}},
        "links": {"type": "object", "description": "Project links: name => URL", "additionalProperties": {"type": "string", "format": "uri"}},
        "main_branch": {"type": "string", "minLength": 1, "description": "Name of the main branch (renames it)"},
        "new_code_period": NEW_CODE_PERIOD,
        "binding": obj(
            {
                "alm": {"enum": d["alm"], "description": "GitHub integration = file name in config/alm/"},
                "repository": {"type": "string", "pattern": "^[^/]+/[^/]+$", "description": "org/repo"},
                "monorepo": {"type": "boolean"},
                "summary_comment_enabled": {"type": "boolean"},
            },
            ["alm", "repository"],
            description="GitHub repository binding (Developer edition+; skipped with a warning on Community Build)",
        ),
    }


def build_schemas(d: Json) -> dict[str, Json]:
    head = lambda title: {"$schema": SCHEMA_BASE, "title": title}  # noqa: E731
    project = head("SonarQube project (projects/<team>/<KEY>.yaml)") | obj(
        {
            "key": {"type": "string", "pattern": d["key_pattern"], "description": "e.g. my-org:my-repo; file name = key with ':' -> '_' (+ __2, __3 if two keys give the same name)"},
            "name": {"type": "string", "minLength": 1},
            "sof_code": {"type": "string", "minLength": 1, "description": "From GitHub; applied as tag sof-<value>"},
            "service_id": {"type": "string", "minLength": 1, "description": "From GitHub; applied as tag service-<value>"},
            **project_properties(d),
        },
        ["key", "name"],
    )
    # Team folders are not a project field (the folder is the team); listed here for tools/issue_to_project.py.
    project["definitions"] = {"team": {"enum": d["teams"]}}
    team = head("Team defaults (projects/<team>/_team.yml)") | obj(project_properties(d))
    conventions = head("Conventions (config/conventions.yaml)") | obj(
        {
            "permission_sets": {
                "type": "object",
                "additionalProperties": {"type": "array", "items": {"enum": PROJECT_PERMISSIONS}, "uniqueItems": True},
            },
            "standard_groups": {"type": "object", "additionalProperties": {"enum": d["permission_sets"]}},
            "standard_tags": {"type": "array", "items": {"type": "string"}},
            "project_key_pattern": {"type": "string", "description": "Regexp every project key must match (default: any key without spaces)"},
        },
        ["permission_sets", "standard_groups", "standard_tags"],
    )
    gate = head("Quality gate (config/quality_gates/<slug>.yaml)") | obj(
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
            "editors": editors(),
        },
        ["name", "is_default"],
    )
    profile = head("Quality profile (config/quality_profiles/<language>/<slug>.yaml)") | obj(
        {
            "name": {"type": "string", "maxLength": 100},
            "language": {"enum": LANGUAGES},
            "parent": {"type": "string", "description": "Built-in or managed profile to inherit rules from, e.g. 'Sonar way'"},
            "is_default": {"type": "boolean"},
            "editors": editors(),
            "rules": obj(
                {
                    "activate": {
                        "type": "object",
                        "description": "rule key (e.g. java:S138 or a custom java:<key>) => severity / params",
                        "propertyNames": {"pattern": "^[a-z0-9]+:[A-Za-z0-9_]+$"},
                        "additionalProperties": obj(
                            {"severity": {"enum": SEVERITIES, "description": "Not for custom rules - set it in config/rules/"},
                             "params": {"type": "object", "additionalProperties": {"type": "string"}}}
                        ),
                    },
                    "deactivate": {"type": "array", "items": {"type": "string", "pattern": "^[a-z0-9]+:[A-Za-z0-9_]+$"}, "uniqueItems": True},
                }
            ),
        },
        ["name", "language", "is_default"],
    )
    rule = head("Custom rule (config/rules/<custom_key>.yaml)") | obj(
        {
            "name": {"type": "string", "minLength": 1},
            "template_key": {"type": "string", "pattern": "^[a-z0-9]+:[A-Za-z0-9_]+$", "description": "Template rule, e.g. java:S124"},
            "markdown_description": {"type": "string", "minLength": 1},
            "severity": {"enum": SEVERITIES},
            "type": {"enum": ["CODE_SMELL", "BUG", "VULNERABILITY", "SECURITY_HOTSPOT"]},
            "status": {"enum": ["READY", "BETA", "DEPRECATED"]},
            "params": {"type": "object", "description": "Template parameters", "additionalProperties": {"type": "string"}},
        },
        ["name", "template_key", "markdown_description"],
    )
    alm = head("GitHub integration (config/alm/<key>.yaml); secrets via TF_VAR_alm_secrets") | obj(
        {
            "url": {"type": "string", "format": "uri", "description": "GitHub API URL, e.g. https://api.github.com"},
            "app_id": {"type": "string"},
            "client_id": {"type": "string"},
        },
        ["url", "app_id", "client_id"],
    )
    instance = head("Instance settings (config/instance.yaml)") | obj(
        {
            "settings": {"type": "object", "propertyNames": {"pattern": "^(sonar|provisioning)\\."}, "additionalProperties": {"type": "string"}},
            "multi_settings": MULTI_SETTINGS | {"propertyNames": {"pattern": "^(sonar|provisioning)\\."}},
            "field_settings": FIELD_SETTINGS | {"propertyNames": {"pattern": "^(sonar|provisioning)\\."}},
            "secured_settings": {
                "type": "array", "uniqueItems": True, "description": "Keys only; values via TF_VAR_secured_settings",
                "items": {"type": "string", "pattern": "\\.secured$"},
            },
            "new_code_period": NEW_CODE_PERIOD,
            "plugins": {"type": "array", "uniqueItems": True, "items": {"type": "string"}, "description": "Marketplace plugin keys"},
        }
    )
    project_list = {"type": "array", "uniqueItems": True, "items": {"type": "string", "pattern": d["key_pattern"]}}
    application = head("Application (config/applications/<key>.yaml) - Developer edition+") | obj(
        {
            "name": {"type": "string", "minLength": 1},
            "description": {"type": "string"},
            "visibility": {"enum": ["public", "private"]},
            "tags": {"type": "array", "items": {"type": "string"}, "uniqueItems": True},
            "projects": project_list,
        },
        ["name"],
    )
    portfolio = head("Portfolio (config/portfolios/<key>.yaml) - Enterprise edition+") | obj(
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
        "team.schema.json": team,
        "conventions.schema.json": conventions,
        "quality_gate.schema.json": gate,
        "quality_profile.schema.json": profile,
        "rule.schema.json": rule,
        "alm.schema.json": alm,
        "instance.schema.json": instance,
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

    keep = "(keep / team default)"
    form = {
        "name": "SonarQube project request",
        "description": "Create, update, rename or delete a SonarQube project. A maintainer approves with the label 'approved-request', which opens a PR.",
        "title": "[SonarQube] <KEY>",
        "labels": ["sonarqube-request"],
        "body": [
            dropdown("action", "Action", ["create", "update", "rename", "delete"], True,
                     "delete stops managing the project (it stays in SonarQube); rename keeps its history"),
            dropdown("team", "Team folder", d["teams"], True, "rename / delete: the team the project is in now"),
            text("key", "Project key", "<org>:<repo_name>, e.g. my-org:my-repo", required=True),
            text("new_key", "New project key", "rename only"),
            text("name", "Project name", "Display name; required for create, empty = keep on update"),
            text("sof_code", "SOF code", "Empty = keep on update"),
            text("service_id", "Service ID", "Empty = keep on update"),
            dropdown("quality_gate", "Quality gate", [keep, *d["gates"]]),
            *[dropdown(f"profile_{lang}", f"Quality profile ({lang})", [keep, *slugs]) for lang, slugs in d["profiles"].items()],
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
    header = "# GENERATED by tools/schemas.py from config/ and projects/ - do not edit by hand.\n"
    return header + yaml.safe_dump(form, sort_keys=False, allow_unicode=True, width=200)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="do not write; exit 1 if anything is out of date")
    p.add_argument("--config-dir", default=CONFIG["config_dir"])
    p.add_argument("--projects-dir", default=CONFIG["projects_dir"])
    p.add_argument("--schemas-dir", default=CONFIG["schemas_dir"])
    p.add_argument("--issue-form", default=CONFIG["issue_form"])
    args = p.parse_args()
    d = collect(Path(args.config_dir), Path(args.projects_dir))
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
