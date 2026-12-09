"""Delete what the bootstrap generated for an environment, to bootstrap it again from a clean start.

  uv run sonar-iac-bootstrap reset [ENV] [--dry-run] [--force]      # mise run bootstrap:reset -- [ENV]

For every environment: environments/<env>/imports.tf, unmanaged.auto.tfvars.json, its own team and view folders
(environments/<env>/projects/<team>, applications/, portfolios/, from generate --into), .bootstrap/<env>/ and
.reports/<env>/; its terraform.auto.tfvars.json goes back to the copy in .bootstrap/<env>/starter/ if the bootstrap
wrote its host.
For the source environment (source_environment of the settings, default: the main one) also the data, back to the
starter: every team folder of data/projects, every object file of data/quality_gates, quality_profiles, applications
and portfolios, then the generated files again (the folders' variables.tf / outputs.tf / terraform.tf, each teams.tf,
the issue form) and environments/base.tfvars.json as it was before the first generate (generate-config keeps that
copy in .bootstrap/<source>/starter/).

It deletes local files only: never a state, never anything in SonarQube. It refuses when the environment's state
holds resources, because their data files would be gone: bin/tofu-state reads the count (this tool runs no OpenTofu
itself). --force skips that check; --dry-run only lists.
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from sonar_iac import folders, issue_form
from sonar_iac.command import Command
from sonar_iac.config import Config
from sonar_iac.platform import ENV_FILE
from sonar_iac.repository import GENERATED, ProjectStore, Repository
from sonar_iac_bootstrap.generate.imports import IMPORTS
from sonar_iac_bootstrap.generate.unmanaged import UNMANAGED
from sonar_iac_bootstrap.settings import source
from sonar_iac_bootstrap.workspace import Workspace

STATE_SCRIPT = Path("bin/tofu-state")


def state_resources(cfg: Config, env: str) -> int:
    """The number of resources in the environment's state, as bin/tofu-state prints it."""
    script = cfg.root / STATE_SCRIPT
    try:
        done = subprocess.run([str(script), env], capture_output=True, text=True)
    except OSError as e:
        sys.exit(f"could not read the state of {env}: {script}: {e.strerror} (--force resets without the check)")
    if done.returncode != 0 or not done.stdout.strip().isdigit():
        sys.exit(f"could not read the state of {env} ({script} {env}): {done.stderr.strip() or done.stdout.strip()}\n--force resets without the check")
    return int(done.stdout)


def generated(cfg: Config, env: str, src: str) -> list[Path]:
    """What the bootstrap wrote for the environment and is on disk: files and whole folders; src: the source environment."""
    root = cfg.environment(env)
    out = [root / IMPORTS, root / UNMANAGED, *(t.path for t in ProjectStore(cfg, root / "projects").teams()), *(root / k for k in folders.VIEWS),
           Workspace.of(cfg, env).dir, cfg.reports / env]
    if env == src:
        repo = Repository(cfg)
        out += [t.path for t in repo.projects.teams()]
        out += [f for kind in folders.KINDS for f in sorted((cfg.data / kind).glob("*.tf")) if f.name not in GENERATED]
    return [p for p in out if p.exists()]


def reset(cfg: Config, env: str, src: str) -> list[str]:
    """Delete it; one line per thing deleted or restored."""
    done = []
    starter = Workspace.of(cfg, env).starter_base
    is_source = env == src
    if is_source and starter.exists():
        shutil.copyfile(starter, cfg.base_file)
        done.append(f"restored {cfg.base_file} (as before the first generate)")
    elif is_source:
        done.append(f"kept {cfg.base_file}: no starter copy at {starter} - restore it from git if a generate changed it")
    host = Workspace.of(cfg, env).starter_host
    if host.exists():
        shutil.copyfile(host, cfg.environment(env) / ENV_FILE)
        done.append(f"restored {cfg.environment(env) / ENV_FILE} (as before the first generate)")
    for path in generated(cfg, env, src):
        if path.is_dir():
            n = sum(1 for f in path.rglob("*") if f.is_file())
            shutil.rmtree(path)
            done.append(f"deleted {path}/ ({n} files)")
        else:
            path.unlink()
            done.append(f"deleted {path}")
    repo = Repository(cfg)
    done += [f"regenerated {rel}" for rel in folders.update(repo)]
    if is_source and issue_form.update(repo):
        done.append(f"regenerated {cfg.issue_form_file}")
    return done


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("env", nargs="?", help="environment to reset (default: main_environment of the configuration)")
    p.add_argument("--force", action="store_true", help="do not read the state: reset even if it holds resources")
    p.add_argument("--dry-run", action="store_true", help="list what would be deleted, delete nothing")
    p.add_argument("--settings", help="bootstrap settings, for source_environment (default: bootstrap_settings of the configuration)")


def run(args: argparse.Namespace, cfg: Config) -> None:
    env, src = cfg.environment_name(args.env), source(cfg, args.settings)
    if args.dry_run:
        print("\n".join(f"would delete {p}{'/' if p.is_dir() else ''}" for p in generated(cfg, env, src)) or f"nothing to delete for {env}")
        return
    if not args.force and (n := state_resources(cfg, env)):
        sys.exit(f"not reset: the state of {env} holds {n} resources, and their data files would be deleted. "
                 f"Empty the state first (or it is the wrong environment); --force resets anyway.")
    print("\n".join(reset(cfg, env, src)) or f"nothing to delete for {env}")


COMMAND = Command("reset", "Delete what the bootstrap generated for an environment (not the state, not SonarQube)", arguments, run, __doc__)
