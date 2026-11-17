"""Generate JSON Schemas (schemas/*.schema.json) and the GitHub issue form dropdowns
from config/ and projects/, so editors autocomplete only values that really exist.

  uv run tools/gen_schema.py           # (re)write the files
  uv run tools/gen_schema.py --check   # exit 1 if any generated file is stale (CI / pre-commit)
"""

import argparse
import json
import sys
from pathlib import Path

import yaml

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG = {
    "config_dir": "config",
    "projects_dir": "projects",
    "schemas_dir": "schemas",
    "issue_form": ".github/ISSUE_TEMPLATE/sonarqube-project.yml",
}
# Project-level permissions SonarQube Community Build accepts.
PROJECT_PERMISSIONS = ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]
# Languages accepted by sonarqube_qualityprofile (provider docs).
LANGUAGES = ["cs", "css", "flex", "go", "java", "js", "jsp", "kotlin", "php", "py", "ruby", "scala", "ts", "vbnet", "web", "xml"]
KEY_PATTERN = "^[A-Z][A-Z0-9]*:[a-z0-9][a-z0-9._-]*$"
# draft-07: best supported by IntelliJ and the VS Code YAML extension.
SCHEMA_BASE = "http://json-schema.org/draft-07/schema#"


def load_yaml(path: Path):
    return yaml.safe_load(path.read_text()) or {}


def collect(config_dir: Path, projects_dir: Path) -> dict:
    conv = load_yaml(config_dir / "conventions.yaml")
    profiles = {
        d.name: sorted(p.stem for p in d.glob("*.yaml"))
        for d in sorted((config_dir / "quality_profiles").iterdir())
        if d.is_dir()
    }
    return {
        "permission_sets": sorted(conv.get("permission_sets", {})),
        "standard_groups": sorted(conv.get("standard_groups", {})),
        "gates": sorted(p.stem for p in (config_dir / "quality_gates").glob("*.yaml")),
        "profiles": profiles,
        "teams": sorted(d.name for d in projects_dir.iterdir() if d.is_dir()),
    }


def obj(properties: dict, required: list[str] | None = None, **extra) -> dict:
    out = {"type": "object", "additionalProperties": False, "properties": properties}
    if required:
        out["required"] = required
    return out | extra


def project_properties(d: dict) -> dict:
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
    }


def build_schemas(d: dict) -> dict[str, dict]:
    head = lambda title: {"$schema": SCHEMA_BASE, "title": title}  # noqa: E731
    project = head("SonarQube project (projects/<team>/<KEY>.yaml)") | obj(
        {
            "key": {"type": "string", "pattern": KEY_PATTERN, "description": "e.g. PAY:checkout; file name = key with ':' -> '_'"},
            "name": {"type": "string", "minLength": 1},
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
        },
        ["permission_sets", "standard_groups", "standard_tags"],
    )
    gate = head("Quality gate (config/quality_gates/<slug>.yaml)") | obj(
        {
            "name": {"type": "string", "maxLength": 100},
            "is_default": {"type": "boolean", "description": "Exactly one gate must be the default"},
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
        },
        ["name", "is_default"],
    )
    profile = head("Quality profile (config/quality_profiles/<language>/<slug>.yaml)") | obj(
        {
            "name": {"type": "string", "maxLength": 100},
            "language": {"enum": LANGUAGES},
            "parent": {"type": "string", "description": "Built-in or managed profile to inherit rules from, e.g. 'Sonar way'"},
            "is_default": {"type": "boolean"},
        },
        ["name", "language", "is_default"],
    )
    return {
        "project.schema.json": project,
        "team.schema.json": team,
        "conventions.schema.json": conventions,
        "quality_gate.schema.json": gate,
        "quality_profile.schema.json": profile,
    }


def build_issue_form(d: dict) -> str:
    def dropdown(id_, label, options, required=False, description=""):
        return {
            "type": "dropdown",
            "id": id_,
            "attributes": {"label": label, "description": description, "options": options},
            "validations": {"required": required},
        }

    def text(id_, label, description, kind="input", required=False):
        return {
            "type": kind,
            "id": id_,
            "attributes": {"label": label, "description": description},
            "validations": {"required": required},
        }

    keep = "(keep / team default)"
    form = {
        "name": "SonarQube project request",
        "description": "Create or update a SonarQube project. A maintainer approves with the label 'approved-request', which opens a PR.",
        "title": "[SonarQube] <KEY>",
        "labels": ["sonarqube-request"],
        "body": [
            dropdown("action", "Action", ["create", "update"], True),
            dropdown("team", "Team folder", d["teams"], True),
            text("key", "Project key", "e.g. PAY:checkout (upper-case prefix, colon, lower-case name)", required=True),
            text("name", "Project name", "Display name; required for create, empty = keep on update"),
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
    header = "# GENERATED by tools/gen_schema.py from config/ and projects/ - do not edit by hand.\n"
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
