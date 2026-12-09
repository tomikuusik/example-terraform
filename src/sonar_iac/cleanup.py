"""Apply a decisions CSV (e.g. the bootstrap's cleanup CSV after editing) to the project files.

Columns used (others are ignored): key, action, team, and optionally sof_code.
  keep (or empty)  nothing
  move             moves the project to data/projects/<team>/ (ProjectStore.move: its old team's values
                   taken in, the new team's local.team composed in), with a moved block in the
                   moved_projects.tf of each environment that calls both folders; a team folder s<N> sets the tag service-<N>, a sof_code
                   cell the tag sof-<code>
  delete           deletes the file and the key in applications / portfolios (as an issue `delete`)
Every row is checked before anything is written; then the folders' generated files (sonar-iac folders), once; then the moved blocks. A delete only
forgets the project (a removed block); the deleted keys go to a CSV for the deletion in SonarQube by hand.

  mise run project:cleanup -- decisions.csv
"""

import argparse
import csv
import sys
from pathlib import Path

from sonar_iac import folders
from sonar_iac.command import Command
from sonar_iac.common import Json, keep_history
from sonar_iac.config import Config
from sonar_iac.projects import FORGET_PLAN, Project, resolved, service_tag, set_tag
from sonar_iac.repository import Repository, TeamFolder

ACTIONS = ("keep", "move", "delete")


class CleanupError(Exception):
    pass


def read_rows(path: Path) -> list[Json]:
    text = path.read_text(encoding="utf-8-sig")
    dialect = csv.Sniffer().sniff(text.partition("\n")[0], delimiters=",;")
    return [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(text.splitlines(), dialect=dialect)]


def check(rows: list[Json], files: dict[str, Project], repo: Repository) -> list[str]:
    errors, seen, projects_dir = [], set(), repo.projects.dir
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
            if not team or "/" in team or team.startswith(".") or not repo.projects.team(team).exists():
                errors.append(f"line {n}: {key}: unknown team {team!r} (a folder in {projects_dir}/)")
            elif key in files and files[key].team != team and (target := repo.projects.team(team).file_for(key)).exists():
                errors.append(f"line {n}: {key}: {target} already exists")
        if action == "delete":
            try:
                repo.view_edits(key, None)
            except ValueError as e:
                errors.append(f"line {n}: {e}")
    return errors


def apply(rows: list[Json], repo: Repository) -> tuple[list[str], list[Json]]:
    """Returns (what was done, one row per deleted project). CleanupError if any row is wrong (nothing written)."""
    store = repo.projects
    try:
        files = {p.key: p for p in store.all()}
    except ValueError as e:
        raise CleanupError(str(e)) from None
    if errors := check(rows, files, repo):
        raise CleanupError("\n".join(errors))
    done, deleted, moves = [], [], []
    for r in rows:
        key, action, team, p = r["key"], r.get("action") or "keep", r.get("team", ""), files[r["key"]]
        if action == "move":
            if p.team != team:
                old_values = TeamFolder(p.path.parent).values()
                if isinstance(tags := resolved(p.attrs, old_values).get("tags"), list):
                    p.attrs["tags"] = [t for t in tags if not (str(t).startswith("service-") and t in old_values.get("tags", []))]
            service_tag(p.attrs, team)
            if r.get("sof_code"):
                set_tag(p.attrs, "sof-", r["sof_code"].lower())
            if p.team == team:
                store.write(p)
                done.append(f"tagged {key}: {p.path}")
                continue
            moves.append((p, store.move(p, store.team(team))))
        elif action == "delete":
            moved = store.delete(p)
            deleted.append({"key": key, "name": p.attrs.get("name", "")})
            done.append(f"deleted {p.path}, removed block in {moved}")
    folders.update(repo)
    for p, new in moves:
        _, lost = repo.root_moves(p, new)
        done.append(f"moved {p.key}: {p.path} -> {new.path}"
                    + "".join(f"; {repo.cfg.environments_dir.as_posix()}/{e} calls only {p.team}: move it there by hand" for e in lost))
    return done, deleted


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("csv", help="decisions CSV: key, action, team[, sof_code]")
    p.add_argument("--out", help="deleted projects (default: <reports_dir>/delete_in_sonarqube.csv)")


def run(args: argparse.Namespace, cfg: Config) -> None:
    try:
        done, deleted = apply(read_rows(Path(args.csv)), Repository(cfg))
    except CleanupError as e:
        sys.exit(str(e))
    print("\n".join(done) or "nothing to do")
    if deleted:
        out = Path(args.out) if args.out else cfg.reports / "delete_in_sonarqube.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=["key", "name"])
            w.writeheader()
            w.writerows(deleted)
        keep_history(out)
        print(f"{len(deleted)} deleted, expect {FORGET_PLAN} -> {out}")


COMMAND = Command("cleanup", "Apply a decisions CSV (key, action keep / move / delete, team) to the project files", arguments, run, __doc__)
