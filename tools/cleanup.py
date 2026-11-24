"""Apply a decisions CSV (e.g. the bootstrap's cleanup CSV after editing) to the project files.

Columns used (others are ignored): key, action, team, and optionally sof_code.
  keep (or empty)  nothing
  move             moves the file to data/projects/<team>/; a team folder s<N> sets service_id N,
                   a sof_code cell sets sof_code
  delete           deletes the file and the key in applications / portfolios (as an issue `delete`)
Every row is checked before anything is written. Deleted keys go to a CSV for the deletion in
SonarQube (OpenTofu never deletes a project) with the `state rm` each environment needs.

  mise run project:cleanup -- decisions.csv
"""

import argparse
import csv
import re
import sys
from pathlib import Path

from tools.lib.common import Json, dump_yaml, keep_history, load_yaml
from tools.lib.projects import delete

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG: Json = {
    "projects_dir": "data/projects",
    "out": ".reports/delete_in_sonarqube.csv",
}
ACTIONS = ("keep", "move", "delete")


class CleanupError(Exception):
    pass


def read_rows(path: Path) -> list[Json]:
    text = path.read_text(encoding="utf-8-sig")  # Excel writes a BOM
    dialect = csv.Sniffer().sniff(text.partition("\n")[0], delimiters=",;")  # Excel uses ';' in some locales
    return [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(text.splitlines(), dialect=dialect)]


def check(rows: list[Json], files: dict[str, Path], projects_dir: Path) -> list[str]:
    errors, seen = [], set()
    for n, r in enumerate(rows, start=2):  # line 1 is the header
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
            elif key in files and files[key].parent.name != team and (projects_dir / team / files[key].name).exists():
                errors.append(f"line {n}: {key}: {projects_dir / team / files[key].name} already exists")
    return errors


def apply(rows: list[Json], projects_dir: Path) -> tuple[list[str], list[Json]]:
    """Returns (what was done, one row per deleted project). CleanupError if any row is wrong (nothing written)."""
    files = {load_yaml(p).get("key"): p for p in projects_dir.glob("*/*.yaml")}
    if errors := check(rows, files, projects_dir):
        raise CleanupError("\n".join(errors))
    done, deleted = [], []
    for r in rows:
        key, action, team, path = r["key"], r.get("action") or "keep", r.get("team", ""), files[r["key"]]
        if action == "move":
            data = load_yaml(path)
            if m := re.fullmatch(r"s(\d+)", team):
                data["service_id"] = m[1]
            if r.get("sof_code"):
                data["sof_code"] = r["sof_code"]
            target = projects_dir / team / path.name
            target.write_text(dump_yaml(data, "../../schemas/project.schema.json"))
            if target != path:
                path.unlink()
            done.append(f"moved {key}: {path} -> {target}")
        elif action == "delete":
            name = load_yaml(path).get("name", "")
            try:
                cmd = delete(projects_dir.parent, path, key)
            except ValueError as e:
                raise CleanupError(f"{e} (rows before it are applied)") from None
            deleted.append({"key": key, "name": name, "state_rm": cmd})
            done.append(f"deleted {path}")
    return done, deleted


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("csv", help="decisions CSV: key, action, team[, sof_code]")
    p.add_argument("--projects-dir", default=CONFIG["projects_dir"])
    p.add_argument("--out", default=CONFIG["out"], help="deleted projects (default: %(default)s)")
    args = p.parse_args()
    try:
        done, deleted = apply(read_rows(Path(args.csv)), Path(args.projects_dir))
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


if __name__ == "__main__":
    main()
