"""Generate the data files (data/) from the raw SonarQube data, plus the
platform data (environments/base.tfvars.json, the roots' variables). Offline - no SonarQube access.

  uv run python -m bootstrap.generate.config

Inputs: raw SonarQube data (bootstrap/fetch/sonarqube.py) and, if present, the per-project
sof_code / service_id (bootstrap/transform/match_projects.py). Folders: data/projects/s<service_id>/,
data/projects/_cleanup/ (no analysis within cleanup_after_days), data/projects/_conflict/ (the GitHub match
is ambiguous - see reports/match.md), data/projects/_unowned/ (no GitHub repository, or one without
service_id). Settings: bootstrap.yaml.

Staged onboarding: --onboard names what this run adds: team folders (s42, _unowned …) and project keys, or `none`
(the platform data, gates and profiles only); default: every project. A run keeps every file that exists and writes
the rest; a project added to a team folder on disk gets its own values in full. --force rewrites everything on disk
and what --onboard adds; a project on disk keeps its folder.
Everything that cannot be expressed in the data files is listed in .bootstrap/reports/config.md -
read it before planning.
"""

import argparse
import json
from pathlib import Path

from bootstrap.generate.config.context import Converter, load_settings
from bootstrap.generate.config.run import convert
from bootstrap.generate.config.write import WRITTEN, write
from tools.lib.common import Json
from tools.lib.platform import BASE_FILE
from tools.lib.projects import all_projects

CONFIG: Json = {
    "snapshot": ".bootstrap/raw/sonarqube",
    "properties": ".bootstrap/derived/project_properties.json",
    "out": ".",
    "env_dir": "environments/main",
    "settings": "bootstrap/bootstrap.yaml",
    "report": ".bootstrap/reports/config.md",
}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--snapshot", default=CONFIG["snapshot"], help="raw SonarQube data (default: %(default)s)")
    p.add_argument("--properties", default=CONFIG["properties"], help="project key => sof_code/service_id; skipped if missing (default: %(default)s)")
    p.add_argument("--out", default=CONFIG["out"], help="repository root for data/ (default: %(default)s)")
    p.add_argument("--env-dir", default=CONFIG["env_dir"], help="root module dir, relative to --out; the platform data goes to base.tfvars.json beside it (default: %(default)s)")
    p.add_argument("--settings", default=CONFIG["settings"], help="mapping settings (default: %(default)s)")
    p.add_argument("--report", default=CONFIG["report"], help="report file (default: %(default)s)")
    p.add_argument("--force", action="store_true", help="overwrite existing data files (never deletes any)")
    p.add_argument("--onboard", help="what this run adds: team folders and project keys (space or comma separated), or none; default: all")
    args = p.parse_args()

    snap = {f.name: json.loads(f.read_text()) for f in Path(args.snapshot).glob("*.json")}
    props_file = Path(args.properties)
    properties = json.loads(props_file.read_text()) if props_file.exists() else {}
    if not props_file.exists():
        print(f"note: {props_file} not found - no sof_code / service_id (run the GitHub fetch + transform steps first)")
    conv = Converter(snap, load_settings(args.settings), properties)
    out = Path(args.out)
    conv.onboarded = {p.key: (p.team, p.module) for p in all_projects(out / "data/projects")}
    conv.force = args.force
    if args.onboard is not None:
        conv.onboard = set() if args.onboard.strip() == "none" else set(args.onboard.replace(",", " ").split())
    tfvars = convert(conv)
    write(conv, tfvars, out, Path(args.env_dir), Path(args.report), args.force)
    written = json.loads((out / WRITTEN).read_text())
    n_projects = sum(1 for k in written["paths"] if k.startswith("data/projects/"))
    n_props = sum(1 for x in snap["projects.json"] if x["key"] in properties)
    print(f"wrote {len(written['paths'])} objects ({n_projects} projects; {len(conv.onboarded)} were on disk; {n_props} in SonarQube have GitHub "
          f"properties) under {out}/data, platform data {'written' if written['platform'] else 'kept'}: {Path(args.env_dir).parent / BASE_FILE}")
    for section, items in sorted(conv.report.items()):
        print(f"  {section}: {len(items)}")
    print(f"Read {args.report} before planning.")


if __name__ == "__main__":
    main()
