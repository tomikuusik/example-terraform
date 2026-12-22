"""sonar-iac-bootstrap: read an existing SonarQube instance, and GitHub if asked (GET only), and write the data files OpenTofu applies."""

import argparse
import os
from pathlib import Path

from sonar_iac_bootstrap import github, platform, projects
from sonar_iac_bootstrap.sonar import Json, Sonar, log
from sonar_iac_bootstrap.write import Output, check_team


def parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--env", required=True, help="the environment: environments/ENV must exist")
    common.add_argument("--adopt-only", action="store_true", help="write the adopt file and no data: for a second environment on the same data")
    team = argparse.ArgumentParser(add_help=False)
    team.add_argument("--team", help="the team folder of a project that no team folder holds yet")
    team.add_argument("--github-org", action="append", metavar="ORG", help="read the custom properties of the organization's repositories: service_id names the team, --team is for the rest (repeatable)")
    main = argparse.ArgumentParser(prog="sonar-iac-bootstrap", description=__doc__)
    commands = main.add_subparsers(dest="command", required=True)
    commands.add_parser("platform", parents=[common], help="gates, profiles, permission templates, settings, portfolios, applications")
    commands.add_parser("project", parents=[common, team], help="one project").add_argument("key")
    commands.add_parser("all", parents=[common, team], help="the platform, then every project")
    return main


def write_projects(api: Sonar, out: Output, env_dir: Path, keys: list[str], single: bool, team: str | None, adopt_only: bool,
                   repositories: dict[str, Json] | None) -> None:
    """Adopt the projects and, unless adopt_only, write their files. `all` replaces the adopt list; one project is added to it."""
    path = env_dir / "adopt.auto.tfvars.json"
    adopted = set(out.adopt(path).get("projects", [])) if single else set()
    out.adopt(path, projects=sorted(adopted | set(keys)))
    if adopt_only and not single:
        return
    if not adopt_only and team is None and (new := [key for key in keys if key not in out.held]):
        raise SystemExit(f"{len(new)} project(s) that no team folder holds, such as {new[0]}: pass --team TEAM")
    log(f"reading {len(keys)} project(s)")
    raw = projects.read_projects(api, keys)
    if adopt_only:
        return
    built_in = {g["name"] for g in api.get("qualitygates/list")["qualitygates"] if g.get("isBuiltIn")}
    placed = github.place(out, {key: github.bound_to(found["binding"]) for key, found in raw.items()}, repositories) if repositories is not None else {}
    teams = set(out.team_folders()) | set(placed.values()) | ({team} if team else set())
    for key, found in raw.items():
        out.put(out.place(key, placed.get(key, team)), projects.project_file(found, teams, built_in, out.note), "projects")


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    root = Path.cwd()
    env_dir = root / "environments" / args.env
    for needed in (root / "teams" / "_template" / "data", env_dir):
        if not needed.is_dir():
            raise SystemExit(f"{needed.relative_to(root)} is missing: run in the repository root")
    if os.environ.get("MISE_ENV", args.env) != args.env:
        raise SystemExit(f"--env {args.env} but MISE_ENV={os.environ['MISE_ENV']}: the connection of one environment would fill the adopt file of another")
    team = check_team(args.team) if getattr(args, "team", None) else None
    api, out = Sonar.from_env(), Output(root)
    repositories = None
    if (orgs := getattr(args, "github_org", None)) and not args.adopt_only:
        log("reading GitHub")
        repositories = github.read_repositories(orgs)
    if args.command in ("platform", "all"):
        log("reading the platform")
        platform.run(api, out, env_dir, args.adopt_only)
    if args.command in ("project", "all"):
        single = args.command == "project"
        write_projects(api, out, env_dir, [args.key] if single else projects.project_keys(api), single, team, args.adopt_only, repositories)
    out.flush()
    print(out.report())
    return 0
