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
--into ENV (SQ-159) writes the projects into that environment's own team folders, environments/<env>/projects/<team>/,
from its own raw data (<bootstrap_dir>/<env>/raw/sonarqube), placed with the main environment's GitHub match; its
workspace records them for generate-imports --env ENV. Gates, profiles, views and the platform data stay the ones of
data/: a project in data/projects is left out, and one whose team is in data/projects or that names a gate or profile
data/ does not define is reported, not written. --onboard and --force work as for the main environment.
A source environment other than the main one (source_environment of the settings, SQ-167) does both in one run: the
platform data, gates, profiles and the views whose projects are all in data/projects (as --onboard none), its own
host and URLs into its terraform.auto.tfvars.json, then its projects into its own team folders (as --into), never
into data/projects: they reach it only by sonar-iac promote.
Everything that cannot be expressed in the data files is listed in .bootstrap/<env>/reports/config.md -
read it before planning.
"""

import argparse
import json
import sys
from pathlib import Path

from sonar_iac.command import Command
from sonar_iac.config import Config
from sonar_iac.repository import ProjectStore
from sonar_iac_bootstrap.generate.config.onboarding import Onboarding
from sonar_iac_bootstrap.generate.config.run import VIEWS_WAITING, Generator
from sonar_iac_bootstrap.generate.config.shared import Shared
from sonar_iac_bootstrap.generate.config.write import Writer
from sonar_iac_bootstrap.lib.snapshot import Snapshot
from sonar_iac_bootstrap.settings import settings_for, source
from sonar_iac_bootstrap.workspace import Workspace


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--into", help="an environment other than the source: write the projects into its own team folders, from its raw data")
    p.add_argument("--snapshot", help="raw SonarQube data (default: <bootstrap_dir>/<--into or source environment>/raw/sonarqube)")
    p.add_argument("--properties", help="project key => sof_code/service_id; skipped if missing (default: <bootstrap_dir>/<source environment>/derived/project_properties.json)")
    p.add_argument("--settings", help="bootstrap settings (default: bootstrap_settings of the configuration, bootstrap/bootstrap.yaml)")
    p.add_argument("--report", help="report file (default: <bootstrap_dir>/<--into or source environment>/reports/config.md)")
    p.add_argument("--force", action="store_true", help="overwrite existing data files (never deletes any)")
    p.add_argument("--onboard", help="what this run adds: team folders and project keys (space or comma separated), or none; default: all")


def run(args: argparse.Namespace, cfg: Config) -> None:
    settings = settings_for(args.settings, cfg)
    src = source(cfg, args.settings)
    into = args.into and cfg.environment_name(args.into)
    if into == src:
        sys.exit(f"--into {into}: {into} is the bootstrap's source, whose run writes its own projects (generate without --into)")
    own = into or (src if src != cfg.main_environment else None)
    ws = Workspace.of(cfg, into or src)
    report = Path(args.report) if args.report else ws.reports / "config.md"
    snapshot = Path(args.snapshot) if args.snapshot else ws.snapshot
    if not list(snapshot.glob("*.json")):
        sys.exit(f"no raw SonarQube data in {snapshot}: run fetch{f' for {into}' if into else ''} first")
    snap = Snapshot.load(snapshot)
    props_file = Path(args.properties) if args.properties else Workspace.of(cfg, src).project_properties
    properties = json.loads(props_file.read_text()) if props_file.exists() else {}
    if not props_file.exists():
        print(f"note: {props_file} not found - no sof_code / service_id (run the GitHub fetch + transform steps first)")
    writer = Writer(cfg, ws)
    waiting = None
    if own and not into:
        platform = Generator(snap, settings, properties, Onboarding.from_disk(ProjectStore(cfg), "none", args.force)).run()
        writer.write(platform, report, args.force, src)
        waiting = platform.report.sections.get(VIEWS_WAITING)
    shared = Shared.from_disk(cfg) if own else None
    store = ProjectStore(cfg, cfg.environment(own) / "projects") if own else ProjectStore(cfg)
    onboarding = Onboarding.from_disk(store, args.onboard, args.force)
    result = Generator(snap, settings, properties, onboarding, shared).run()
    if own and shared:
        if not into:
            result.report.sections.pop(VIEWS_WAITING, None)
            result.report.sections |= {VIEWS_WAITING: waiting} if waiting else {}
        writer.write_into(result, report, args.force, own, shared)
    else:
        writer.write(result, report, args.force, src)
    written = json.loads(ws.written.read_text())
    n_projects = sum(1 for k in written["paths"] if k.startswith("data/projects/"))
    n_props = sum(1 for x in snap["projects.json"] if x["key"] in properties)
    print(f"recorded {len(written['paths'])} objects ({n_projects} projects; {len(onboarding.onboarded)} were on disk; {n_props} in SonarQube have GitHub "
          f"properties) under {store.dir.parent if own else cfg.data}, platform data {'written' if written['platform'] else 'kept'}: {cfg.base_file}")
    for section, items in sorted(result.report.sections.items()):
        print(f"  {section}: {len(items)}")
    print(f"Read {report} before planning.")


COMMAND = Command("generate-config", "Write the data files and the platform data from the raw SonarQube data", arguments, run, __doc__)
