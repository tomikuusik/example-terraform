"""sonar-iac-bootstrap: read an existing SonarQube instance, and GitHub if asked (GET only), and write the data files OpenTofu applies."""

import argparse
import os
import sys
from pathlib import Path

import requests

from sonar_iac_bootstrap import github, kinds, moves, platform, projects
from sonar_iac_bootstrap.sonar import Sonar, log
from sonar_iac_bootstrap.write import Output, check_team


def parser() -> argparse.ArgumentParser:
    env = argparse.ArgumentParser(add_help=False)
    env.add_argument("--env", required=True, help="the environment: environments/ENV must exist")
    common = argparse.ArgumentParser(add_help=False, parents=[env])
    common.add_argument("--adopt-only", action="store_true", help="write the adopt file and no data: for a second environment on the same data")
    team = argparse.ArgumentParser(add_help=False)
    team.add_argument("--team", type=check_team, help="the team folder of a project that no team folder holds yet")
    team.add_argument("--github-org", action="append", metavar="ORG", help="read the custom properties of the organization's repositories: service_id names the team, --team is for the rest (repeatable)")
    main = argparse.ArgumentParser(prog="sonar-iac-bootstrap", description=__doc__)
    main.set_defaults(names=[], team=None, github_org=None, adopt_only=False)  # for the commands without them
    commands = main.add_subparsers(dest="command", required=True)
    commands.add_parser("all", parents=[common, team], help="the platform, then every project")
    commands.add_parser("platform", parents=[common], help=f"{', '.join(kinds.KINDS)} and settings")
    for name, kind in kinds.KINDS.items():
        example = "LANGUAGE/NAME" if kind.by_language else "NAME"
        commands.add_parser(name, parents=[common], help=f"the {kind.label}, or the named ones").add_argument("names", nargs="*", metavar=example)
    commands.add_parser("settings", parents=[env], help="the global settings and the new code definition")
    commands.add_parser("projects", parents=[common, team], help="the projects, or the named ones").add_argument("names", nargs="*", metavar="KEY")
    commands.add_parser("moves", help="read `tofu show -json` of a plan, print the moved and removed blocks that keep what it would destroy")
    return main


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.command == "moves":
        return moves.main(sys.stdin, sys.stdout)
    root = Path.cwd()
    for needed in (root / "teams" / "_template" / "data", root / "environments" / args.env):
        if not needed.is_dir():
            raise SystemExit(f"{needed.relative_to(root)} is missing: run in the repository root")
    if os.environ.get("MISE_ENV", args.env) != args.env:
        raise SystemExit(f"--env {args.env} but MISE_ENV={os.environ['MISE_ENV']}: the connection of one environment would fill the adopt file of another")
    try:
        run(args, Output(root, args.env))
    except requests.JSONDecodeError:
        raise SystemExit("nothing written: an answer is not JSON: check the URL in SONAR_HOST, and in GITHUB_API_URL if it is set") from None
    except requests.RequestException as error:
        raise SystemExit(f"nothing written: {error}") from None
    return 0


def run(args: argparse.Namespace, out: Output) -> None:
    api = Sonar.from_env()
    repositories = None
    if args.github_org and not args.adopt_only:
        log("reading GitHub")
        repositories = github.read_repositories(args.github_org)
    for name, kind in kinds.KINDS.items():
        if args.command in (name, "platform", "all"):
            kinds.run(kind, api, out, args.names, args.adopt_only)
    if args.command in ("settings", "platform", "all") and not args.adopt_only:
        data = platform.settings(api, out)
        out.put(out.root / "platform" / "generated" / "settings.json", data, "settings", len(data["settings"]))
    if args.command in ("projects", "all"):
        projects.run(api, out, args.names, args.team, args.adopt_only, repositories)
    out.flush()
    print(out.report())
