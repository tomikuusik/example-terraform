"""sonar-iac-bootstrap: bootstrap this repository from an existing SonarQube (+ GitHub custom properties).
STRICTLY READ-ONLY: SonarQube and GitHub are only read (GET), OpenTofu is never run. The commands write local files
only (.bootstrap/<env>/, data/, the issue form, the source's terraform.auto.tfvars.json, environments/<env>/imports.tf and
unmanaged.auto.tfvars.json, environments/<env>/projects/ with INTO). Plans
and applies are yours.

  uv run sonar-iac-bootstrap all [ENV]         # fetch + transform + generate, then prints the manual steps
  uv run sonar-iac-bootstrap <step> [ENV]      # one step: fetch transform generate
  uv run sonar-iac-bootstrap <command>         # one part of a step, with its own flags (--help)
  uv run sonar-iac-bootstrap reset [ENV]       # delete what the bootstrap generated, to start again

ENV is an environment (a folder of environments/); without one, the main environment. The source environment
(source_environment of the settings, default: the main one) reads GitHub and generates data/, which every
environment shares; a source other than the main one writes its projects into its own team folders
(environments/<source>/projects/<team>), never data/projects. Any other environment is only adopted: its instance is
fetched to .bootstrap/<env>/ and environments/<env>/imports.tf is written for what the data files describe and that
instance has. No data file is written for it. With INTO=<env> it is onboarded instead: its own projects go to its own
team folders (environments/<env>/projects/<team>), from its own raw data. Every generate writes the environment's
catch-all map (unmanaged.auto.tfvars.json): its projects that no data file defines.

generate writes the import blocks too - from the model of the data files + raw SonarQube data, no plan needed.
Review your plan as a spreadsheet afterwards: mise run plan:csv -- ENV. Connection data comes from the environment -
SONAR_HOST / SONAR_TOKEN, or SONAR_HOST_<ENV> / SONAR_TOKEN_<ENV> for one environment - define it in
.mise.local.toml (see .mise.local.toml.example) and run this through `mise run bootstrap -- <step> [ENV]`.

The steps take their settings from flags or, without one, from the environment:
  SETTINGS     bootstrap settings (default: bootstrap/bootstrap.yaml)
  INTO=<env>   the environment of every step, and `generate` writes its projects into its own folders
  ONBOARD=...  what `generate` adds: team folders and project keys, or none (the platform only); default: all
  FORCE=1      let `generate` overwrite existing data files (it never deletes any)
  SKIP_EXISTING=1  `fetch`: keep the SonarQube files already in .bootstrap/<env>/raw/sonarqube/ and fetch only the rest
  NO_GITHUB=1  skip the GitHub fetch + match (no sof_code / service_id)
"""

import argparse
import contextlib
import os
import sys
from collections.abc import Sequence

from sonar_iac import issue_form
from sonar_iac.command import Command, dispatch
from sonar_iac.config import Config
from sonar_iac_bootstrap import reset
from sonar_iac_bootstrap.fetch import github, sonarqube
from sonar_iac_bootstrap.generate import cleanup, imports, moved, unmanaged
from sonar_iac_bootstrap.generate.config import command as config
from sonar_iac_bootstrap.settings import source
from sonar_iac_bootstrap.transform import github_properties, match_projects

MANUAL_PLAN = """
Next, by hand (the tools never run OpenTofu):
  cd {root}
  mise exec -- tofu init
  mise exec -- tofu plan -out=plan.tfplan
  mise exec -- tofu show -json plan.tfplan > plan.json
  cd ../.. && mise run plan:csv -- {env}
"""
PARTS: list[Command] = [
    sonarqube.COMMAND,
    github.COMMAND,
    github_properties.COMMAND,
    match_projects.COMMAND,
    config.COMMAND,
    imports.COMMAND,
    unmanaged.COMMAND,
    cleanup.COMMAND,
    moved.COMMAND,
    reset.COMMAND,
]


def part(cfg: Config, command: Command, *argv: str) -> None:
    """Run one part with its own flags, as `sonar-iac-bootstrap <part> <argv>` does."""
    print(f"==> {command.name}", file=sys.stderr, flush=True)
    p = argparse.ArgumentParser(prog=f"sonar-iac-bootstrap {command.name}")
    command.arguments(p)
    command.run(p.parse_args(argv), cfg)


def step_arguments(p: argparse.ArgumentParser) -> None:
    env = os.environ
    p.add_argument("env", nargs="?", help="environment to bootstrap (default: main_environment of the configuration)")
    p.add_argument("--settings", default=env.get("SETTINGS"), help="bootstrap settings (default: $SETTINGS, else bootstrap_settings of the configuration)")
    p.add_argument("--no-github", action="store_true", default=bool(env.get("NO_GITHUB")), help="skip the GitHub fetch and match (default: $NO_GITHUB set)")
    p.add_argument("--skip-existing", action="store_true", default=bool(env.get("SKIP_EXISTING")), help="fetch: keep the SonarQube files already saved (default: $SKIP_EXISTING set)")
    p.add_argument("--force", action="store_true", default=bool(env.get("FORCE")), help="generate: overwrite existing data files (default: $FORCE set)")
    p.add_argument("--into", default=env.get("INTO"), help="the environment, whose projects generate writes into its own team folders (default: $INTO)")
    p.add_argument("--onboard", default=env.get("ONBOARD"), help="generate: team folders and project keys to add, or none (default: $ONBOARD, else all)")


def settings(args: argparse.Namespace) -> list[str]:
    return ["--settings", args.settings] if args.settings else []


def environment(args: argparse.Namespace, cfg: Config) -> str:
    """The environment of the step: --into, else the argument, else the main one."""
    if args.into and args.env and args.env != args.into:
        sys.exit(f"--into {args.into} and the environment {args.env} differ: give one")
    return cfg.environment_name(args.into or args.env)


def adopts(args: argparse.Namespace, cfg: Config) -> str | None:
    """The environment when the step only adopts it: any but the source, whose bootstrap generates data/."""
    env = environment(args, cfg)
    return None if env == source(cfg, args.settings) else env


def fetch(args: argparse.Namespace, cfg: Config) -> None:
    part(cfg, sonarqube.COMMAND, "--env", environment(args, cfg), *settings(args), *(["--skip-existing"] if args.skip_existing else []))
    if not args.no_github and not adopts(args, cfg):
        part(cfg, github.COMMAND, *settings(args))


def transform(args: argparse.Namespace, cfg: Config) -> None:
    if env := adopts(args, cfg):
        print(f"nothing to transform for {env}: the GitHub match places projects in data/, which {source(cfg, args.settings)}'s bootstrap generates")
        return
    if args.no_github:
        print("NO_GITHUB set - skipping the GitHub match")
        return
    part(cfg, github_properties.COMMAND, *settings(args))
    part(cfg, match_projects.COMMAND, *settings(args))


def generate(args: argparse.Namespace, cfg: Config) -> None:
    env = environment(args, cfg)
    flags = [*settings(args), *(["--force"] if args.force else []), *(["--onboard", args.onboard] if args.onboard is not None else [])]
    if args.into:
        part(cfg, config.COMMAND, *flags, "--into", env)
    elif env == source(cfg, args.settings):
        part(cfg, config.COMMAND, *flags)
        with open(os.devnull, "w") as quiet, contextlib.redirect_stdout(quiet):
            part(cfg, issue_form.COMMAND)
    part(cfg, imports.COMMAND, "--env", env, *settings(args))
    part(cfg, unmanaged.COMMAND, "--env", env)
    if env == source(cfg, args.settings):
        part(cfg, cleanup.COMMAND, *settings(args))


def everything(args: argparse.Namespace, cfg: Config) -> None:
    fetch(args, cfg)
    transform(args, cfg)
    generate(args, cfg)
    env = environment(args, cfg)
    print(MANUAL_PLAN.format(env=env, root=cfg.environment(env)), end="")


STEPS: list[Command] = [
    Command("all", "fetch + transform + generate, then prints the manual steps", step_arguments, everything, __doc__),
    Command("fetch", "Read SonarQube and, unless --no-github, the GitHub custom properties", step_arguments, fetch, __doc__),
    Command("transform", "Match the projects to the GitHub repositories", step_arguments, transform, __doc__),
    Command("generate", "Write the data files, the issue form, imports.tf, the catch-all map and the cleanup CSVs", step_arguments, generate, __doc__),
]


def main(argv: Sequence[str] | None = None) -> None:
    dispatch("sonar-iac-bootstrap", __doc__ or "", [*STEPS, *PARTS], argv)
