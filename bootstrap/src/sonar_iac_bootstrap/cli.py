"""sonar-iac-bootstrap: bootstrap this repository from an existing SonarQube (+ GitHub custom properties).
STRICTLY READ-ONLY: SonarQube and GitHub are only read (GET), OpenTofu is never run. The commands write local files
only (.bootstrap/, data/, the issue form, environments/base.tfvars.json + imports.tf). Plans and applies are yours.

  uv run sonar-iac-bootstrap all         # fetch + transform + generate, then prints the manual steps
  uv run sonar-iac-bootstrap <step>      # one step: fetch transform generate
  uv run sonar-iac-bootstrap <command>   # one part of a step, with its own flags (--help)

generate writes the import blocks too - from the data files + raw SonarQube data, no plan needed. Review your plan
as a spreadsheet afterwards: mise run plan:csv. Connection data comes from the environment - define it in
.mise.local.toml (see .mise.local.toml.example) and run this through `mise run bootstrap -- <step>`.

The steps take their settings from flags or, without one, from the environment:
  SETTINGS     bootstrap settings (default: bootstrap/bootstrap.yaml)
  ONBOARD=...  what `generate` adds: team folders and project keys, or none (the platform only); default: all
  FORCE=1      let `generate` overwrite existing data files (it never deletes any)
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
from sonar_iac_bootstrap.fetch import github, sonarqube
from sonar_iac_bootstrap.generate import cleanup, imports, moved
from sonar_iac_bootstrap.generate.config import command as config
from sonar_iac_bootstrap.transform import github_properties, match_projects

MANUAL_PLAN = """
Next, by hand (the tools never run OpenTofu):
  cd environments/main
  mise exec -- tofu init
  mise exec -- tofu plan -out=plan.tfplan
  mise exec -- tofu show -json plan.tfplan > plan.json
  cd ../.. && mise run plan:csv
"""
PARTS: list[Command] = [
    sonarqube.COMMAND,
    github.COMMAND,
    github_properties.COMMAND,
    match_projects.COMMAND,
    config.COMMAND,
    imports.COMMAND,
    cleanup.COMMAND,
    moved.COMMAND,
]


def part(cfg: Config, command: Command, *argv: str) -> None:
    """Run one part with its own flags, as `sonar-iac-bootstrap <part> <argv>` does."""
    print(f"==> {command.name}", file=sys.stderr, flush=True)
    p = argparse.ArgumentParser(prog=f"sonar-iac-bootstrap {command.name}")
    command.arguments(p)
    command.run(p.parse_args(argv), cfg)


def step_arguments(p: argparse.ArgumentParser) -> None:
    env = os.environ
    p.add_argument("--settings", default=env.get("SETTINGS"), help="bootstrap settings (default: $SETTINGS, else bootstrap_settings of the configuration)")
    p.add_argument("--no-github", action="store_true", default=bool(env.get("NO_GITHUB")), help="skip the GitHub fetch and match (default: $NO_GITHUB set)")
    p.add_argument("--force", action="store_true", default=bool(env.get("FORCE")), help="generate: overwrite existing data files (default: $FORCE set)")
    p.add_argument("--onboard", default=env.get("ONBOARD"), help="generate: team folders and project keys to add, or none (default: $ONBOARD, else all)")


def settings(args: argparse.Namespace) -> list[str]:
    return ["--settings", args.settings] if args.settings else []


def fetch(args: argparse.Namespace, cfg: Config) -> None:
    part(cfg, sonarqube.COMMAND)
    if not args.no_github:
        part(cfg, github.COMMAND, *settings(args))


def transform(args: argparse.Namespace, cfg: Config) -> None:
    if args.no_github:
        print("NO_GITHUB set - skipping the GitHub match")
        return
    part(cfg, github_properties.COMMAND, *settings(args))
    part(cfg, match_projects.COMMAND, *settings(args))


def generate(args: argparse.Namespace, cfg: Config) -> None:
    part(cfg, config.COMMAND, *settings(args), *(["--force"] if args.force else []),
         *(["--onboard", args.onboard] if args.onboard is not None else []))
    with open(os.devnull, "w") as quiet, contextlib.redirect_stdout(quiet):  # its "wrote …" line is noise here
        part(cfg, issue_form.COMMAND)
    part(cfg, imports.COMMAND)
    part(cfg, cleanup.COMMAND, *settings(args))


def everything(args: argparse.Namespace, cfg: Config) -> None:
    fetch(args, cfg)
    transform(args, cfg)
    generate(args, cfg)
    print(MANUAL_PLAN, end="")


STEPS: list[Command] = [
    Command("all", "fetch + transform + generate, then prints the manual steps", step_arguments, everything, __doc__),
    Command("fetch", "Read SonarQube and, unless --no-github, the GitHub custom properties", step_arguments, fetch, __doc__),
    Command("transform", "Match the projects to the GitHub repositories", step_arguments, transform, __doc__),
    Command("generate", "Write the data files, the issue form, imports.tf and the cleanup CSVs", step_arguments, generate, __doc__),
]


def main(argv: Sequence[str] | None = None) -> None:
    dispatch("sonar-iac-bootstrap", __doc__ or "", [*STEPS, *PARTS], argv)
