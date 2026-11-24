"""Carry out an approved cleanup candidate in the data files: the `approved-cleanup` label on a
`cleanup-candidate` issue (cleanup-to-pr.yml). The candidate comes from the issue's marker (cleanup_issues).

  project           delete its file and its key in applications / portfolios (as an issue `delete`)
  gate, unused      delete its file: the apply deletes the gate
  gate, duplicate   point every quality_gate that names it (project files, _defaults.yml) at merge_into, then
                    delete its file; project_overrides that name it are listed, to edit by hand
  profile           delete its file; the profile has prevent_destroy, so each environment needs a
                    `state rm` before the apply, and the profile is then deleted in SonarQube by hand

A gate or profile is checked again first: one that is no longer a candidate (used again, exempt) is refused.
So is a project without a file (unmanaged).

  ISSUE_BODY=... uv run python -m tools.approve_cleanup --github-output "$GITHUB_OUTPUT"
"""

import argparse
import os
import re
import sys
import uuid
from datetime import date
from pathlib import Path

import yaml

from tools.candidates import CandidatesError, find, load_overrides, load_projects, split_exempt
from tools.cleanup_issues import MARKER
from tools.lib.common import Json, load_yaml
from tools.lib.projects import delete, find_project, folder_files, project_files, scalar

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG: Json = {
    "env_var": "ISSUE_BODY",
    "root": ".",
}
PROFILE = 'module.stack.sonarqube_qualityprofile.this["{}"]'


class ApproveError(Exception):
    pass


def environments(root: Path) -> list[str]:
    return sorted(f.parent.name for f in (root / "environments").glob("*/main.tf"))


def project_dirs(root: Path) -> list[Path]:
    # shortcut: extra_projects_dirs assumed at environments/<env>/projects, as in tools/candidates.py
    return [root / "data" / "projects", *sorted(d for d in (root / "environments").glob("*/projects") if d.is_dir())]


def current(root: Path, cid: str) -> Json:
    """The candidate as it is now, from the data files; ApproveError if it no longer is one."""
    try:
        found = find(root / "data", load_projects(project_dirs(root)), load_overrides(root / "environments"))
        keep, _ = split_exempt(found, date.today())
    except CandidatesError as e:
        raise ApproveError(str(e)) from None
    if (c := next((c for c in keep if c["id"] == cid), None)) is None:
        raise ApproveError(f"{cid} is no longer a cleanup candidate (used again or exempt): nothing changed")
    return c


def repoint(root: Path, old: str, new: str) -> list[Path]:
    """Point every project file / _defaults.yml whose quality_gate is `old` at `new`; nothing written on error."""
    line = re.compile(rf"^(quality_gate:[ \t]*)(['\"]?){re.escape(old)}\2([ \t]*(?:#.*)?)$", re.M)
    edits = {}
    for d in project_dirs(root):
        for f in [*project_files(d), *folder_files(d, "_defaults.yml")]:
            if (load_yaml(f) or {}).get("quality_gate") != old:
                continue
            text = line.sub(lambda m: m[1] + scalar(new) + m[3], f.read_text())
            if (yaml.safe_load(text) or {}).get("quality_gate") != new:
                raise ApproveError(f"{f}: could not change quality_gate {old} (flow style?) - edit it by hand")
            edits[f] = text
    for f, text in edits.items():
        f.write_text(text)
    return list(edits)


def approve(root: Path, cid: str) -> tuple[str, str]:
    """(PR title, PR body notes) after the change; ApproveError (nothing written) if it can't be done."""
    kind, _, ref = cid.partition(":")
    envs = environments(root)
    if kind == "project":
        path = next((p for d in project_dirs(root) if (p := find_project(d, ref))), None)
        if path is None:
            raise ApproveError(f"{ref} has no project file (unmanaged): delete it in SonarQube by hand")
        try:
            cmd = delete(root / "data", path, ref)
        except ValueError as e:
            raise ApproveError(str(e)) from None
        rms = "\n".join(cmd.replace("<env>", e) for e in envs)
        return f"Cleanup: delete project {ref}", (
            f"Deletes `{path.relative_to(root)}` and the key in applications and portfolios.\n\n"
            f"Before the apply, forget the project in each environment (it stays in SonarQube; delete it there if wanted):\n\n"
            f"```bash\n{rms}\n```")
    if kind not in ("gate", "profile"):
        raise ApproveError(f"unknown candidate {cid!r}")
    c = current(root, cid)
    file = Path(c["file"])
    if kind == "profile":
        file.unlink()
        rms = "\n".join(f"tofu -chdir=environments/{e} state rm '{PROFILE.format(ref)}'" for e in envs)
        return f"Cleanup: delete quality profile {c['name']} ({ref.split('/')[0]})", (
            f"Deletes `{file.relative_to(root)}`. The profile has `prevent_destroy`: before the apply, forget it in "
            f"each environment, then delete it in SonarQube by hand (with its rules tuned in the UI):\n\n"
            f"```bash\n{rms}\n```")
    if c["rule"] != "duplicate":
        file.unlink()
        return f"Cleanup: delete quality gate {c['name']}", f"Deletes `{file.relative_to(root)}`: the apply deletes the gate."
    target = c["merge_into"]
    changed = repoint(root, ref, target)
    file.unlink()
    pattern = re.compile(rf"quality_gate\s*=\s*\"{re.escape(ref)}\"")
    overrides = [str(f.relative_to(root)) for f in sorted((root / "environments").glob("*/main.tf")) if pattern.search(f.read_text())]
    notes = (f"Merges quality gate `{ref}` into `{target}` (same conditions): {len(changed)} file(s) now name `{target}`, "
             f"`{file.relative_to(root)}` is deleted, and the apply deletes the gate.")
    if overrides:
        notes += f"\n\n**Edit before merging:** `project_overrides` name `{ref}` in " + ", ".join(f"`{o}`" for o in overrides) + "."
    return f"Cleanup: merge quality gate {c['name']} into {target}", notes


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--env-var", default=CONFIG["env_var"], help="variable holding the issue body (default: %(default)s)")
    p.add_argument("--root", default=CONFIG["root"], help="repository root (default: %(default)s)")
    p.add_argument("--github-output", help="append title= and body= to this file (GitHub Actions $GITHUB_OUTPUT)")
    args = p.parse_args()
    if not (m := MARKER.search(os.environ.get(args.env_var, ""))):
        sys.exit(f"no <!-- cleanup:... --> marker in ${args.env_var}")
    try:
        title, body = approve(Path(args.root), m[1])
    except ApproveError as e:
        sys.exit(str(e))
    print(f"{title}\n\n{body}")
    if args.github_output:
        eof = f"EOF_{uuid.uuid4().hex}"  # a delimiter the text can't contain
        with open(args.github_output, "a") as f:
            f.write(f"title={' '.join(title.split())}\nbody<<{eof}\n{body}\n{eof}\n")


if __name__ == "__main__":
    main()
