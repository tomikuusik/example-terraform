"""Generate the data files (modules/platform/, config/, projects/) from the raw SonarQube data, plus the
variables of the root module. Offline - no SonarQube access.

  uv run python -m bootstrap.generate.config

Inputs: raw SonarQube data (bootstrap/fetch/sonarqube.py) and, if present, the per-project
sof_code / service_id (bootstrap/transform/match_projects.py). Folders: projects/s<service_id>/,
projects/_cleanup/ (no analysis within cleanup_after_days), projects/_conflict/ (the GitHub match
is ambiguous - see reports/match.md), projects/_unowned/ (no GitHub repository, or one without
service_id). Every project is generated. Settings: bootstrap.yaml.
Everything that cannot be expressed in the data files is listed in .bootstrap/reports/config.md -
read it before planning.
"""

import argparse
import json
from pathlib import Path

from bootstrap.generate.config.context import Converter, load_settings
from bootstrap.generate.config.run import convert
from bootstrap.generate.config.write import write
from tools.lib.common import Json

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG: Json = {
    "snapshot": ".bootstrap/raw/sonarqube",
    "properties": ".bootstrap/derived/project_properties.json",  # optional
    "out": ".",
    "env_dir": "environments/main",
    "settings": "bootstrap/bootstrap.yaml",
    "report": ".bootstrap/reports/config.md",
}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--snapshot", default=CONFIG["snapshot"], help="raw SonarQube data (default: %(default)s)")
    p.add_argument("--properties", default=CONFIG["properties"], help="project key => sof_code/service_id; skipped if missing (default: %(default)s)")
    p.add_argument("--out", default=CONFIG["out"], help="repository root for config/ and projects/ (default: %(default)s)")
    p.add_argument("--env-dir", default=CONFIG["env_dir"], help="root module dir, relative to --out (default: %(default)s)")
    p.add_argument("--settings", default=CONFIG["settings"], help="mapping settings (default: %(default)s)")
    p.add_argument("--report", default=CONFIG["report"], help="report file (default: %(default)s)")
    p.add_argument("--force", action="store_true", help="overwrite existing data files (never deletes any)")
    args = p.parse_args()

    snap = {f.name: json.loads(f.read_text()) for f in Path(args.snapshot).glob("*.json")}
    props_file = Path(args.properties)
    properties = json.loads(props_file.read_text()) if props_file.exists() else {}
    if not props_file.exists():
        print(f"note: {props_file} not found - no sof_code / service_id (run the GitHub fetch + transform steps first)")
    conv = Converter(snap, load_settings(args.settings), properties)
    tfvars = convert(conv)
    out = Path(args.out)
    write(conv, tfvars, out, Path(args.env_dir), Path(args.report), args.force)
    n_projects = sum(1 for k in conv.files if k.startswith("projects/") and not k.endswith("_team.yml"))
    n_props = sum(1 for x in snap["projects.json"] if x["key"] in properties)
    print(f"wrote {len(conv.files)} files ({n_projects} projects, {n_props} with GitHub properties) "
          f"under {out}/ and {Path(args.env_dir) / 'terraform.auto.tfvars.json'}")
    for section, items in sorted(conv.report.items()):
        print(f"  {section}: {len(items)}")
    print(f"Read {args.report} before planning.")


if __name__ == "__main__":
    main()
