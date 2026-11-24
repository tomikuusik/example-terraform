"""Apply a decisions CSV (e.g. the bootstrap's cleanup CSV after editing) to the project files.

Columns used (others are ignored): key, action, move_to, and optionally sof_code.
  keep (or empty)  nothing
  move             moves the file to data/projects/<move_to>/ (a folder path); a folder named s<N> sets service_id N,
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
from tools.lib.projects import delete, project_files

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG: Json = {
    "projects_dir": "data/projects",
    "out": ".reports/delete_in_sonarqube.csv",
}
ACTIONS = ("keep", "move", "delete")
FOLDER_PATH = r"[^/.][^/]*(/[^/.][^/]*)*"  # relative, no .. (as modules/data checks a folder path)


class CleanupError(Exception):
    pass


def read_rows(path: Path) -> list[Json]:
    text = path.read_text(encoding="utf-8-sig")  # Excel writes a BOM
    dialect = csv.Sniffer().sniff(text.partition("\n")[0], delimiters=",;")  # Excel uses ';' in some locales
    return [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(text.splitlines(), dialect=dialect)]


def check(rows: list[Json], files: dict[str, Path], projects_dir: Path) -> list[str]:
    errors, seen = [], set()
    for n, r in enumerate(rows, start=2):  # line 1 is the header
        key, action, folder = r.get("key", ""), r.get("action", "") or "keep", r.get("move_to", "")
        if action not in ACTIONS:
            errors.append(f"line {n}: {key}: action must be {', '.join(ACTIONS)} or empty, got {action!r}")
        if key not in files:
            errors.append(f"line {n}: no project file has key {key!r}")
        if key in seen:
            errors.append(f"line {n}: {key} is in more than one row")
        seen.add(key)
        if action == "move":
            if not re.fullmatch(FOLDER_PATH, folder) or not (projects_dir / folder).is_dir():
                errors.append(f"line {n}: {key}: unknown folder {folder!r} (a folder path in {projects_dir}/)")
            elif key in files and files[key].parent != projects_dir / folder and (projects_dir / folder / files[key].name).exists():
                errors.append(f"line {n}: {key}: {projects_dir / folder / files[key].name} already exists")
    return errors


def apply(rows: list[Json], projects_dir: Path) -> tuple[list[str], list[Json]]:
    """Returns (what was done, one row per deleted project). CleanupError if any row is wrong (nothing written)."""
    files = {load_yaml(p).get("key"): p for p in project_files(projects_dir)}
    if errors := check(rows, files, projects_dir):
        raise CleanupError("\n".join(errors))
    done, deleted = [], []
    for r in rows:
        key, action, folder, path = r["key"], r.get("action") or "keep", r.get("move_to", ""), files[r["key"]]
        if action == "move":
            data = load_yaml(path)
            if m := re.fullmatch(r"s(\d+)", Path(folder).name):
                data["service_id"] = m[1]
            if r.get("sof_code"):
                data["sof_code"] = r["sof_code"]
            target = projects_dir / folder / path.name
            to_repository_root = "../" * (len(target.relative_to(projects_dir).parts) + 1)
            target.write_text(dump_yaml(data, f"{to_repository_root}schemas/project.schema.json"))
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
    p.add_argument("csv", help="decisions CSV: key, action, move_to[, sof_code]")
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
