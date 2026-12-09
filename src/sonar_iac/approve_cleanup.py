"""Carry out an approved cleanup candidate in the data files: the `approved-cleanup` label on a
`cleanup-candidate` issue (cleanup-to-pr.yml). The candidate comes from the issue's marker (cleanup_issues).

  project           delete its file and its key in applications / portfolios (as an issue `delete`)
  gate, unused      delete its file: the apply deletes the gate
  gate, duplicate   point every var.gates.<gate>.name (project files, _team.tf) at merge_into, then delete its file
  profile           delete its file and forget it (a removed block in its folder's moved.tf): the profile
                    stays in SonarQube, to be deleted there by hand

Then the folders' generated files (sonar-iac folders). A gate or profile is checked again first: one that is no longer a candidate (used again, exempt) is refused.
So is an exempt project, and a project without a file (unmanaged).

  ISSUE_BODY=... uv run sonar-iac approve-cleanup [--pull-request DIR]
"""

import argparse
import os
import re
import sys
from datetime import date
from pathlib import Path

from sonar_iac import folders, pull_request
from sonar_iac.candidates import CandidatesError, find, load_projects, split_exempt
from sonar_iac.cleanup_issues import MARKER
from sonar_iac.command import Command
from sonar_iac.common import Json
from sonar_iac.config import Config
from sonar_iac.projects import FORGET_PLAN, MOVED, append, removed_block
from sonar_iac.repository import Repository


class ApproveError(Exception):
    pass


def current(repo: Repository, cid: str) -> Json:
    """The candidate as it is now, from the data files; ApproveError if it no longer is one."""
    try:
        found = find(repo.cfg.data, load_projects(repo.stores()))
        keep, _ = split_exempt(found, date.today())
    except CandidatesError as e:
        raise ApproveError(str(e)) from None
    if (c := next((c for c in keep if c["id"] == cid), None)) is None:
        raise ApproveError(f"{cid} is no longer a cleanup candidate (used again or exempt): nothing changed")
    return c


def repoint(repo: Repository, old: str, new: str) -> list[Path]:
    """Point every var.gates.<old>.name in the project files and _team.tf at <new>."""
    ref = re.compile(rf"\bvar\.gates\.{re.escape(old)}\.name\b")
    changed = []
    for store in repo.stores():
        for f in sorted(store.dir.glob("*/*.tf")):
            if ref.search(text := f.read_text()):
                f.write_text(ref.sub(f"var.gates.{new}.name", text))
                changed.append(f)
    return changed


def approve(repo: Repository, cid: str) -> tuple[str, str]:
    """(PR title, PR body notes) after the change; ApproveError (nothing written) if it can't be done."""
    kind, _, ref = cid.partition(":")
    root = repo.root
    if kind == "project":
        try:
            store, p = next(((s, p) for s in repo.stores() if (p := s.find(ref))), (None, None))
            if store is None or p is None:
                raise ApproveError(f"{ref} has no project file (unmanaged): delete it in SonarQube by hand")
            exempt = load_projects(repo.stores())[ref]["cleanup_exempt"]
            if exempt and not split_exempt([{"file": str(p.path), "evidence": "", "cleanup_exempt": exempt}], date.today())[0]:
                raise ApproveError(f"{ref} is exempt from cleanup ({exempt}): nothing changed")
            path, moved = p.path, store.delete(p)
        except (ValueError, CandidatesError) as e:
            raise ApproveError(str(e)) from None
        folders.update(repo)
        return f"Cleanup: delete project {ref}", (
            f"Deletes `{path.relative_to(root)}` and the key in applications and portfolios, and forgets the project: "
            f"a `removed` block in `{moved.relative_to(root)}`. Expect {FORGET_PLAN}.")
    if kind not in ("gate", "profile"):
        raise ApproveError(f"unknown candidate {cid!r}")
    c = current(repo, cid)
    file = Path(c["file"])
    if kind == "profile":
        file.unlink()
        append(file.parent / MOVED, removed_block(f"module.{ref}"))
        folders.update(repo)
        return f"Cleanup: delete quality profile {c['name']} ({ref})", (
            f"Deletes `{file.relative_to(root)}` and forgets the profile: a `removed` block in "
            f"`{(file.parent / MOVED).relative_to(root)}`. Expect {FORGET_PLAN}; its rules tuned in the UI stay with it.")
    if c["rule"] != "duplicate":
        file.unlink()
        folders.update(repo)
        return f"Cleanup: delete quality gate {c['name']}", f"Deletes `{file.relative_to(root)}`: the apply deletes the gate."
    target = c["merge_into"]
    changed = repoint(repo, ref, target)
    file.unlink()
    folders.update(repo)
    notes = (f"Merges quality gate `{ref}` into `{target}` (same conditions): {len(changed)} file(s) now name `{target}`, "
             f"`{file.relative_to(root)}` is deleted, and the apply deletes the gate.")
    return f"Cleanup: merge quality gate {c['name']} into {target}", notes


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--env-var", help="variable holding the issue body (default: issue_body_env_var of the configuration, ISSUE_BODY)")
    p.add_argument("--pull-request", metavar="DIR", help="write the pull request's title and body.md to this folder (bin/gh-pull-request)")


def run(args: argparse.Namespace, cfg: Config) -> None:
    env_var = args.env_var or cfg.issue_body_env_var
    if not (m := MARKER.search(os.environ.get(env_var, ""))):
        sys.exit(f"no <!-- cleanup:... --> marker in ${env_var}")
    try:
        title, body = approve(Repository(cfg), m[1])
    except ApproveError as e:
        sys.exit(str(e))
    print(f"{title}\n\n{body}")
    if args.pull_request:
        pull_request.write(Path(args.pull_request), title, f"Approved in the issue; generated by `sonar-iac approve-cleanup`.\n\n{body}")


COMMAND = Command("approve-cleanup", "Carry out an approved cleanup candidate ($ISSUE_BODY) in the data files", arguments, run, __doc__)
