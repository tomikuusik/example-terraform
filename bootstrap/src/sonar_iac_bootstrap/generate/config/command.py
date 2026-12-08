"""Generate the data files (data/) from the raw SonarQube data, plus the
platform data (environments/base.tfvars.json, the roots' variables). Offline - no SonarQube access.

  uv run sonar-iac-bootstrap generate-config

Inputs: raw SonarQube data (sonar-iac-bootstrap fetch-sonarqube) and, if present, the per-project
sof_code / service_id (sonar-iac-bootstrap transform-match). Folders: data/projects/s<service_id>/,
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
import sys
from pathlib import Path

from sonar_iac.command import Command
from sonar_iac.config import Config
from sonar_iac.projects import all_projects
from sonar_iac_bootstrap.generate.config.context import Converter
from sonar_iac_bootstrap.generate.config.run import convert
from sonar_iac_bootstrap.generate.config.write import write
from sonar_iac_bootstrap.settings import settings_for
from sonar_iac_bootstrap.workspace import Workspace


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--snapshot", help="raw SonarQube data (default: <bootstrap_dir>/raw/sonarqube)")
    p.add_argument("--properties", help="project key => sof_code/service_id; skipped if missing (default: <bootstrap_dir>/derived/project_properties.json)")
    p.add_argument("--settings", help="bootstrap settings (default: bootstrap_settings of the configuration, bootstrap/bootstrap.yaml)")
    p.add_argument("--report", help="report file (default: <bootstrap_dir>/reports/config.md)")
    p.add_argument("--force", action="store_true", help="overwrite existing data files (never deletes any)")
    p.add_argument("--onboard", help="what this run adds: team folders and project keys (space or comma separated), or none; default: all")


def run(args: argparse.Namespace, cfg: Config) -> None:
    if (cfg.data_dir, cfg.modules_dir) != (Path("data"), Path("modules")):
        # shortcut: the generator's relative `source` paths assume data/ and modules/; SQ-89 computes them from the configuration
        sys.exit("generate-config writes only to data/ and modules/ of the root: leave data_dir and modules_dir at their defaults")
    ws = Workspace.of(cfg)
    report = Path(args.report) if args.report else ws.reports / "config.md"
    snap = {f.name: json.loads(f.read_text()) for f in (Path(args.snapshot) if args.snapshot else ws.snapshot).glob("*.json")}
    props_file = Path(args.properties) if args.properties else ws.project_properties
    properties = json.loads(props_file.read_text()) if props_file.exists() else {}
    if not props_file.exists():
        print(f"note: {props_file} not found - no sof_code / service_id (run the GitHub fetch + transform steps first)")
    conv = Converter(snap, settings_for(args.settings, cfg), properties)
    conv.onboarded = {p.key: (p.team, p.module) for p in all_projects(cfg.projects)}
    conv.force = args.force
    if args.onboard is not None:
        conv.onboard = set() if args.onboard.strip() == "none" else set(args.onboard.replace(",", " ").split())
    tfvars = convert(conv)
    write(conv, tfvars, cfg, ws, report, args.force)
    written = json.loads(ws.written.read_text())
    n_projects = sum(1 for k in written["paths"] if k.startswith("data/projects/"))
    n_props = sum(1 for x in snap["projects.json"] if x["key"] in properties)
    print(f"wrote {len(written['paths'])} objects ({n_projects} projects; {len(conv.onboarded)} were on disk; {n_props} in SonarQube have GitHub "
          f"properties) under {cfg.data}, platform data {'written' if written['platform'] else 'kept'}: {cfg.base_file}")
    for section, items in sorted(conv.report.items()):
        print(f"  {section}: {len(items)}")
    print(f"Read {report} before planning.")


COMMAND = Command("generate-config", "Write the data files and the platform data from the raw SonarQube data", arguments, run, __doc__)
