"""Generate the GitHub issue form (.github/ISSUE_TEMPLATE/sonarqube-project.yml) from the platform data
(environments/base.tfvars.json + environments/main) and the module names in data/, so its dropdowns offer only
what exists, and the actions issue_actions.py registers. sonar-iac issue checks a request against the same values.

  uv run sonar-iac issue-form           # (re)write the form
  uv run sonar-iac issue-form --check   # exit 1 if it is stale, or a file under data/ is not read (bin/check)
"""

import argparse
import sys
from pathlib import Path

import yaml

from sonar_iac.command import Command
from sonar_iac.common import Json
from sonar_iac.config import Config
from sonar_iac.hcl import literal, modules
from sonar_iac.issue_actions import ACTIONS, KEEP, RequestError
from sonar_iac.platform import KEY_PATTERN
from sonar_iac.repository import Repository

__all__ = ["KEEP", "build_issue_form", "collect", "parse_body", "unread", "update"]


def collect(repo: Repository) -> Json:
    """What a request may name: the key pattern and permission sets of the main environment, gate and profile module
    names (profiles by language), team folders (not _<name>), application keys."""
    data_dir = repo.cfg.data
    conv = repo.platform()
    profiles: dict[str, list[str]] = {}
    for m, a in sorted(modules(data_dir / "quality_profiles").items()):
        profiles.setdefault(literal(a["language"], f"quality_profiles/{m}.language"), []).append(m)
    return {
        "key_pattern": conv.get("project_key_pattern", KEY_PATTERN),
        "permission_sets": sorted(conv.get("permission_sets", {})),
        "standard_groups": sorted(conv.get("standard_groups", {})),
        "gates": sorted(modules(data_dir / "quality_gates")),
        "profiles": profiles,
        "teams": [t.name for t in repo.projects.teams() if not t.name.startswith("_")],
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
    """The form as YAML: no anchors, and no team dropdowns while there is no team (GitHub needs an option)."""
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
            dropdown("action", "Action", list(ACTIONS), True,
                     "delete stops managing the project (it stays in SonarQube); rename and move keep its history; "
                     "team creates a team folder with the values below as its projects' shared values"),
            *([dropdown("team", "Team folder", list(d["teams"]), description="Every action but team; rename / move / delete: the team the project is in now")]
              if d["teams"] else []),
            text("team_name", "New team folder", "team only: lower-case letters, digits and _, e.g. s4711 or payments"),
            *([dropdown("new_team", "Move to team", list(d["teams"]), description="move only")] if d["teams"] else []),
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


def parse_body(body: str, form: Json) -> Json:
    """The body of an issue opened from the form, as GitHub renders it (`### <label>`, a blank line, the answer),
    as field id => answer. A heading that is no label of the form belongs to the answer above it; a label that
    appears twice is refused, as an answer could otherwise override an earlier one."""
    ids = {field["attributes"]["label"]: field["id"] for field in form.get("body", []) if "id" in field}
    out: Json = {}
    current: str | None = None
    for line in body.replace("\r\n", "\n").split("\n"):
        if line.startswith("### ") and line[4:].strip() in ids:
            current = ids[line[4:].strip()]
            if current in out:
                raise RequestError(f"the form label {line[4:].strip()!r} appears twice; remove it from the answers")
            out[current] = ""
        elif current is not None:
            out[current] += line + "\n"
    return {k: v.strip() for k, v in out.items()}


def update(repo: Repository, path: Path | None = None) -> bool:
    """Write the form if it differs from what the data give now; whether it was written."""
    path, text = path or repo.cfg.issue_form_file, build_issue_form(collect(repo))
    if path.exists() and path.read_text() == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return True


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--check", action="store_true", help="do not write; exit 1 if anything is out of date")
    p.add_argument("--issue-form", help="the form to write (default: .github/ISSUE_TEMPLATE/sonarqube-project.yml)")


def run(args: argparse.Namespace, cfg: Config) -> None:
    if ignored := unread(cfg.data):
        for f in ignored:
            print(f"ignored by OpenTofu: {f} - data/<kind>/*.tf, data/projects/<team>/*.tf", file=sys.stderr)
        sys.exit(1)
    repo, path = Repository(cfg), Path(args.issue_form) if args.issue_form else cfg.issue_form_file
    if path.exists() and path.read_text() == build_issue_form(collect(repo)):
        print("issue form up to date")
    elif args.check:
        sys.exit(f"stale: {path} - run `mise run issue-form` and commit the result")
    else:
        update(repo, path)
        print(f"wrote {path}")


COMMAND = Command("issue-form", "Write the GitHub issue form from the platform data and the module names in data/ (--check: fail if stale)", arguments, run, __doc__)
