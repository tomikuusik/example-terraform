"""Apply a decisions CSV (e.g. the bootstrap's cleanup CSV after editing) to the project files.

Columns used (others are ignored): key, action, team, and optionally sof_code.
  keep (or empty)  nothing
  move             moves the project to data/projects/<team>/ (src/sonar_iac/projects.py move: its old team's values
                   taken in, the new team's local.team composed in), with a moved block in the
                   moved_projects.tf of each environment that calls both folders; a team folder s<N> sets the tag service-<N>, a sof_code
                   cell the tag sof-<code>
  delete           deletes the file and the key in applications / portfolios (as an issue `delete`)
Every row is checked before anything is written; then the folders' generated files (sonar-iac folders). Deleted keys go to a CSV for the deletion in
SonarQube (OpenTofu never deletes a project) with the `state rm` each environment needs.

  mise run project:cleanup -- decisions.csv
"""

import argparse
import csv
import sys
from pathlib import Path

from sonar_iac import folders
from sonar_iac.command import Command
from sonar_iac.common import Json, keep_history
from sonar_iac.projects import PROJECTS, Project, all_projects, delete, file_for, move, root_moves, service_tag, set_tag, view_edits

CONFIG: Json = {
    "root": ".",
    "out": ".reports/delete_in_sonarqube.csv",
}
ACTIONS = ("keep", "move", "delete")


class CleanupError(Exception):
    pass


def read_rows(path: Path) -> list[Json]:
    text = path.read_text(encoding="utf-8-sig")  # Excel writes a BOM
    dialect = csv.Sniffer().sniff(text.partition("\n")[0], delimiters=",;")  # Excel uses ';' in some locales
    return [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(text.splitlines(), dialect=dialect)]


def check(rows: list[Json], files: dict[str, Project], projects_dir: Path) -> list[str]:
    errors, seen = [], set()
    for n, r in enumerate(rows, start=2):
        key, action, team = r.get("key", ""), r.get("action", "") or "keep", r.get("team", "")
        if action not in ACTIONS:
            errors.append(f"line {n}: {key}: action must be {', '.join(ACTIONS)} or empty, got {action!r}")
        if key not in files:
            errors.append(f"line {n}: no project file has key {key!r}")
        if key in seen:
            errors.append(f"line {n}: {key} is in more than one row")
        seen.add(key)
        if action == "move":
            if not team or "/" in team or team.startswith(".") or not (projects_dir / team).is_dir():
                errors.append(f"line {n}: {key}: unknown team {team!r} (a folder in {projects_dir}/)")
            elif key in files and files[key].team != team and file_for(projects_dir / team, key).exists():
                errors.append(f"line {n}: {key}: {file_for(projects_dir / team, key)} already exists")
        if action == "delete":
            try:
                view_edits(projects_dir.parent, key, None)
            except ValueError as e:
                errors.append(f"line {n}: {e}")
    return errors


def apply(rows: list[Json], root: Path) -> tuple[list[str], list[Json]]:
    """Returns (what was done, one row per deleted project). CleanupError if any row is wrong (nothing written)."""
    projects_dir = root / PROJECTS
    try:
        files = {p.key: p for p in all_projects(projects_dir)}
    except ValueError as e:
        raise CleanupError(str(e)) from None
    if errors := check(rows, files, projects_dir):
        raise CleanupError("\n".join(errors))
    done, deleted = [], []
    for r in rows:
        key, action, team, p = r["key"], r.get("action") or "keep", r.get("team", ""), files[r["key"]]
        if action == "move":
            service_tag(p.attrs, team)
            if r.get("sof_code"):
                set_tag(p.attrs, "sof-", r["sof_code"].lower())
            if p.team == team:
                p.write()
                done.append(f"tagged {key}: {p.path}")
                continue
            new = move(p, projects_dir / team)
            folders.update(root)  # teams.tf calls the new folder before root_moves reads it
            _, lost = root_moves(root, p, new)
            done.append(f"moved {key}: {p.path} -> {new.path}" + "".join(f"; environments/{e} calls only {p.team}: move it there by hand" for e in lost))
        elif action == "delete":
            cmd = delete(root / "data", p)  # its view edits passed check()
            deleted.append({"key": key, "name": p.attrs.get("name", ""), "state_rm": cmd})
            done.append(f"deleted {p.path}")
    folders.update(root)
    return done, deleted


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("csv", help="decisions CSV: key, action, team[, sof_code]")
    p.add_argument("--root", default=CONFIG["root"], help="repository root (default: %(default)s)")
    p.add_argument("--out", default=CONFIG["out"], help="deleted projects (default: %(default)s)")


def run(args: argparse.Namespace) -> None:
    try:
        done, deleted = apply(read_rows(Path(args.csv)), Path(args.root))
    except CleanupError as e:
        sys.exit(str(e))
    print("\n".join(done) or "nothing to do")
    if deleted:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=["key", "name", "state_rm"])
            w.writeheader()
            w.writerows(deleted)
        keep_history(out)
        print(f"{len(deleted)} deleted: delete them in SonarQube and run each `state rm` before the apply -> {out}")


COMMAND = Command("cleanup", "Apply a decisions CSV (key, action keep / move / delete, team) to the project files", arguments, run, __doc__)
