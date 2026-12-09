"""Write the catch-all map of an environment (SQ-159): every project of its raw SonarQube data that no data file
defines, neither data/projects nor the environment's own environments/<env>/projects, with its name and visibility.
modules/unmanaged keeps them in the state until a team folder takes them over.

  uv run sonar-iac-bootstrap generate-unmanaged [--env ENV]

Output: environments/<env>/unmanaged.auto.tfvars.json, {"unmanaged": {"<key>": {"name": ..., "visibility": ...}}},
keys sorted. Projects the token could not read are not in the raw data, so not in the map.
"""

import argparse
import sys
from pathlib import Path

from sonar_iac import folders
from sonar_iac.command import Command
from sonar_iac.common import Json
from sonar_iac.config import Config
from sonar_iac.repository import ProjectStore, Repository
from sonar_iac_bootstrap.lib.snapshot import Snapshot
from sonar_iac_bootstrap.workspace import Workspace

UNMANAGED = "unmanaged.auto.tfvars.json"


def unmanaged(snap: Snapshot, defined: set[str]) -> Json:
    return {"unmanaged": {p["key"]: {"name": p["name"], "visibility": p["visibility"]}
                          for p in sorted(snap["projects.json"], key=lambda p: p["key"]) if p["key"] not in defined}}


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--env", help="environment: its raw data is read, its root gets the map (default: main_environment of the configuration)")


def run(args: argparse.Namespace, cfg: Config) -> None:
    env = cfg.environment_name(args.env)
    snapshot = Workspace.of(cfg, env).snapshot
    if not list(snapshot.glob("*.json")):
        sys.exit(f"no raw SonarQube data in {snapshot}: run fetch for {env} first")
    stores = [ProjectStore(cfg), ProjectStore(cfg, cfg.environment(env) / "projects")]
    data = unmanaged(Snapshot.load(snapshot), {p.key for s in stores for p in s.all()})
    path: Path = cfg.environment(env) / UNMANAGED
    folders.write_unmanaged(path.parent, data["unmanaged"])
    print(f"wrote {path}: {len(data['unmanaged'])} project(s) no data file defines")
    for rel in folders.update(Repository(cfg)):
        print(f"wrote {rel}")


COMMAND = Command("generate-unmanaged", "Write the environment's catch-all map: its projects no data file defines", arguments, run, __doc__)
