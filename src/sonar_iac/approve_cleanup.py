"""Carry out an approved cleanup candidate in the data files: the `approved-cleanup` label on a
`cleanup-candidate` issue (cleanup-to-pr.yml). The candidate comes from the issue's marker (cleanup_issues).

  project           delete its file and its key in applications / portfolios (as an issue `delete`)
  gate, unused      delete its file: the apply deletes the gate
  gate, duplicate   point every var.gates.<gate>.name (project files, _team.tf) at merge_into, then delete its file
  profile           delete its file; the profile has prevent_destroy, so each environment needs a
                    `state rm` before the apply, and the profile is then deleted in SonarQube by hand

Then the folders' generated files (sonar-iac folders). A gate or profile is checked again first: one that is no longer a candidate (used again, exempt) is refused.
So is a project without a file (unmanaged).

  ISSUE_BODY=... uv run sonar-iac approve-cleanup --github-output "$GITHUB_OUTPUT"
"""

import argparse
import os
import re
import sys
import uuid
from datetime import date
from pathlib import Path

from sonar_iac import folders
from sonar_iac.candidates import CandidatesError, find, load_projects, project_dirs, split_exempt
from sonar_iac.cleanup_issues import MARKER
from sonar_iac.command import Command
from sonar_iac.common import Json
from sonar_iac.platform import environments
from sonar_iac.projects import delete, find_project

CONFIG: Json = {
    "env_var": "ISSUE_BODY",
    "root": ".",
}
PROFILE = "module.profiles.module.{}"  # the profile, its editor grants and rules


class ApproveError(Exception):
    pass


def current(root: Path, cid: str) -> Json:
    """The candidate as it is now, from the data files; ApproveError if it no longer is one."""
    try:
        found = find(root / "data", load_projects(project_dirs(root / "data", root / "environments")))
        keep, _ = split_exempt(found, date.today())
    except CandidatesError as e:
        raise ApproveError(str(e)) from None
    if (c := next((c for c in keep if c["id"] == cid), None)) is None:
        raise ApproveError(f"{cid} is no longer a cleanup candidate (used again or exempt): nothing changed")
    return c


def repoint(root: Path, old: str, new: str) -> list[Path]:
    """Point every var.gates.<old>.name in the project files and _team.tf at <new>."""
    ref = re.compile(rf"\bvar\.gates\.{re.escape(old)}\.name\b")
    changed = []
    for d in project_dirs(root / "data", root / "environments"):
        for f in sorted(d.glob("*/*.tf")):
            if ref.search(text := f.read_text()):
                f.write_text(ref.sub(f"var.gates.{new}.name", text))
                changed.append(f)
    return changed


def approve(root: Path, cid: str) -> tuple[str, str]:
    """(PR title, PR body notes) after the change; ApproveError (nothing written) if it can't be done."""
    kind, _, ref = cid.partition(":")
    envs = environments(root)
    if kind == "project":
        try:
            p = next((p for d in project_dirs(root / "data", root / "environments") if (p := find_project(d, ref))), None)
            if p is None:
                raise ApproveError(f"{ref} has no project file (unmanaged): delete it in SonarQube by hand")
            path, cmd = p.path, delete(root / "data", p)
        except ValueError as e:
            raise ApproveError(str(e)) from None
        folders.update(root)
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
        folders.update(root)
        rms = "\n".join(f"tofu -chdir=environments/{e} state rm '{PROFILE.format(ref)}'" for e in envs)
        return f"Cleanup: delete quality profile {c['name']} ({ref})", (
            f"Deletes `{file.relative_to(root)}`. The profile has `prevent_destroy`: before the apply, forget it in "
            f"each environment, then delete it in SonarQube by hand (with its rules tuned in the UI):\n\n"
            f"```bash\n{rms}\n```")
    if c["rule"] != "duplicate":
        file.unlink()
        folders.update(root)
        return f"Cleanup: delete quality gate {c['name']}", f"Deletes `{file.relative_to(root)}`: the apply deletes the gate."
    target = c["merge_into"]
    changed = repoint(root, ref, target)
    file.unlink()
    folders.update(root)
    notes = (f"Merges quality gate `{ref}` into `{target}` (same conditions): {len(changed)} file(s) now name `{target}`, "
             f"`{file.relative_to(root)}` is deleted, and the apply deletes the gate.")
    return f"Cleanup: merge quality gate {c['name']} into {target}", notes


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--env-var", default=CONFIG["env_var"], help="variable holding the issue body (default: %(default)s)")
    p.add_argument("--root", default=CONFIG["root"], help="repository root (default: %(default)s)")
    p.add_argument("--github-output", help="append title= and body= to this file (GitHub Actions $GITHUB_OUTPUT)")


def run(args: argparse.Namespace) -> None:
    if not (m := MARKER.search(os.environ.get(args.env_var, ""))):
        sys.exit(f"no <!-- cleanup:... --> marker in ${args.env_var}")
    try:
        title, body = approve(Path(args.root), m[1])
    except ApproveError as e:
        sys.exit(str(e))
    print(f"{title}\n\n{body}")
    if args.github_output:
        eof = f"EOF_{uuid.uuid4().hex}"
        with open(args.github_output, "a") as f:
            f.write(f"title={' '.join(title.split())}\nbody<<{eof}\n{body}\n{eof}\n")


COMMAND = Command("approve-cleanup", "Carry out an approved cleanup candidate ($ISSUE_BODY) in the data files", arguments, run, __doc__)
