"""Generate the GitHub issue form (.github/ISSUE_TEMPLATE/sonarqube-project.yml) from the platform data
(environments/base.tfvars.json + environments/main) and the module names in data/, so its dropdowns offer only
what exists. sonar-iac issue checks a request against the same values.

  uv run sonar-iac issue-form           # (re)write the form
  uv run sonar-iac issue-form --check   # exit 1 if it is stale, or a file under data/ is not read (pre-commit)
"""

import argparse
import sys
from pathlib import Path

import yaml

from sonar_iac.command import Command
from sonar_iac.common import Json
from sonar_iac.hcl import literal, modules
from sonar_iac.platform import ENV_DIR, KEY_PATTERN, load_platform

CONFIG: Json = {
    "env_dir": ENV_DIR,
    "data_dir": "data",
    "issue_form": ".github/ISSUE_TEMPLATE/sonarqube-project.yml",
}
KEEP = "(keep / team default)"


def collect(env_dir: Path, data_dir: Path) -> Json:
    """What a request may name: the key pattern, permission sets, gate and profile module names (profiles by
    language), team folders (not _<name>), application keys."""
    conv = load_platform(env_dir)
    profiles: dict[str, list[str]] = {}
    for m, a in sorted(modules(data_dir / "quality_profiles").items()):
        profiles.setdefault(literal(a["language"], f"quality_profiles/{m}.language"), []).append(m)
    return {
        "key_pattern": conv.get("project_key_pattern", KEY_PATTERN),
        "permission_sets": sorted(conv.get("permission_sets", {})),
        "standard_groups": sorted(conv.get("standard_groups", {})),
        "gates": sorted(modules(data_dir / "quality_gates")),
        "profiles": profiles,
        "teams": sorted(d.name for d in (data_dir / "projects").iterdir() if d.is_dir() and not d.name.startswith("_")),
        "alm": sorted(conv.get("alm", {})),
        "applications": sorted(literal(a["key"], f"applications/{m}.key") for m, a in modules(data_dir / "applications").items()),
    }


def unread(data_dir: Path) -> list[Path]:
    """Files under data/ that OpenTofu does not read: not data/<kind>/*.tf or data/projects/<team>/*.tf (dotfiles aside)."""
    return sorted(
        f for f in data_dir.rglob("*")
        if f.is_file() and not f.name.startswith(".")
        and not (f.suffix == ".tf" and len(f.relative_to(data_dir).parts) == (3 if f.relative_to(data_dir).parts[0] == "projects" else 2))
    )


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
        "description": "Create, update, rename, move or delete a SonarQube project, or create a team folder. A maintainer approves with the label 'approved-request', which opens a PR.",
        "title": "[SonarQube] <KEY>",
        "labels": ["sonarqube-request"],
        "body": [
            dropdown("action", "Action", ["create", "update", "rename", "move", "delete", "team"], True,
                     "delete stops managing the project (it stays in SonarQube); rename and move keep its history; "
                     "team creates a team folder with the values below as its projects' shared values"),
            dropdown("team", "Team folder", d["teams"], description="Every action but team; rename / move / delete: the team the project is in now"),
            text("team_name", "New team folder", "team only: lower-case letters, digits and _, e.g. s4711 or payments"),
            dropdown("new_team", "Move to team", d["teams"], description="move only"),
            text("key", "Project key", "<org>:<repo_name>, e.g. my-org:my-repo; every action but team"),
            text("new_key", "New project key", "rename only"),
            text("name", "Project name", "Display name; create only (later, rename in the SonarQube UI)"),
            text("sof_code", "SOF code", "Tag sof-<code>; empty = keep on update"),
            text("service_id", "Service ID", "Tag service-<id>; empty = keep on update"),
            dropdown("quality_gate", "Quality gate", [KEEP, *d["gates"]]),
            *[dropdown(f"profile_{lang}", f"Quality profile ({lang})", [KEEP, *names]) for lang, names in d["profiles"].items()],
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
    return yaml.safe_dump(form, sort_keys=False, allow_unicode=True, width=200)


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--check", action="store_true", help="do not write; exit 1 if anything is out of date")
    p.add_argument("--env-dir", default=CONFIG["env_dir"], help="root whose platform data (base + its own) the form offers")
    p.add_argument("--data-dir", default=CONFIG["data_dir"])
    p.add_argument("--issue-form", default=CONFIG["issue_form"])


def run(args: argparse.Namespace) -> None:
    if ignored := unread(Path(args.data_dir)):
        for f in ignored:
            print(f"ignored by OpenTofu: {f} - data/<kind>/*.tf, data/projects/<team>/*.tf", file=sys.stderr)
        sys.exit(1)
    path, text = Path(args.issue_form), build_issue_form(collect(Path(args.env_dir), Path(args.data_dir)))
    if path.exists() and path.read_text() == text:
        print("issue form up to date")
        return
    if args.check:
        sys.exit(f"stale: {path} - run `mise run issue-form` and commit the result")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    print(f"wrote {path}")


COMMAND = Command("issue-form", "Write the GitHub issue form from the platform data and the module names in data/ (--check: fail if stale)", arguments, run, __doc__)
