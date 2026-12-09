"""Grab raw GitHub data with the `gh` CLI: the repository custom property values and the
repository list of every org listed in bootstrap.yaml (github.orgs). Read-only. No interpretation happens here;
sonar-iac-bootstrap transform-properties parses the files.

  uv run sonar-iac-bootstrap fetch-github                 # orgs from bootstrap.yaml
  uv run sonar-iac-bootstrap fetch-github --org my-org    # one org

Runs `gh api --method GET --paginate --jq '.[]' orgs/<org>/properties/values` and writes the
response unchanged (all pages joined) - a list of {repository_name, repository_full_name,
properties: [{property_name, value}]} - to <out>/<org>.json; and `orgs/<org>/repos` unchanged to
<repos-out>/<org>.json (archived, pushed_at for the cleanup CSV; if the token cannot list them,
a warning, and those columns stay empty).
Authentication is gh's own: `gh auth login`, or GH_TOKEN / GITHUB_TOKEN (GitHub
Enterprise: GH_ENTERPRISE_TOKEN) in .mise.local.toml. The token needs read access to the
org's custom properties.
"""

import argparse
import json
import subprocess
from pathlib import Path

from sonar_iac.command import Command
from sonar_iac.common import Json
from sonar_iac.config import Config
from sonar_iac_bootstrap.lib.sonar import log
from sonar_iac_bootstrap.settings import settings_for, source
from sonar_iac_bootstrap.workspace import Workspace


def gh_command(org: str, host: str, path: str = "properties/values") -> list[str]:
    """--method GET is explicit: gh switches to POST when fields are given, never here."""
    return ["gh", "api", "--method", "GET", "--hostname", host, "--paginate", "--jq", ".[]",
            "-H", "X-GitHub-Api-Version: 2022-11-28", f"orgs/{org}/{path}?per_page=100"]


def fetch_org(org: str, host: str, path: str = "properties/values") -> list[Json]:
    try:
        r = subprocess.run(gh_command(org, host, path), capture_output=True, text=True, check=True)
    except FileNotFoundError:
        raise SystemExit("`gh` not found - install the GitHub CLI (https://cli.github.com)") from None
    except subprocess.CalledProcessError as e:
        raise SystemExit(f"gh api failed for org {org}: {e.stderr.strip()}") from None
    return [json.loads(line) for line in r.stdout.splitlines() if line]


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--settings", help="bootstrap settings (default: bootstrap_settings of the configuration, bootstrap/bootstrap.yaml)")
    p.add_argument("--org", action="append", help="org to fetch (repeatable; default: github.orgs from the settings)")
    p.add_argument("--out", help="output directory (default: <bootstrap_dir>/<source environment>/raw/github)")
    p.add_argument("--repos-out", help="repository lists (default: <bootstrap_dir>/<source environment>/raw/github_repos)")


def run(args: argparse.Namespace, cfg: Config) -> None:
    ws = Workspace.of(cfg, source(cfg, args.settings))
    gh = settings_for(args.settings, cfg).github
    orgs = args.org or gh.orgs
    if not orgs:
        raise SystemExit(f"no orgs: set github.orgs in {args.settings or cfg.bootstrap_settings_file} or pass --org")
    out = Path(args.out) if args.out else ws.github
    out.mkdir(parents=True, exist_ok=True)
    for i, org in enumerate(orgs, 1):
        log(f"github org {org} ({i}/{len(orgs)}) ...")
        repos = fetch_org(org, gh.host)
        (out / f"{org}.json").write_text(json.dumps(repos, indent=1, sort_keys=True) + "\n")
        print(f"{org}: {len(repos)} repositories -> {out / f'{org}.json'}")
        try:
            listed = fetch_org(org, gh.host, "repos")
        except SystemExit as e:
            log(f"warning: repository list not fetched ({e}) - archived / pushed_at stay empty in the cleanup CSV")
            continue
        repos_out = Path(args.repos_out) if args.repos_out else ws.github_repos
        repos_out.mkdir(parents=True, exist_ok=True)
        (repos_out / f"{org}.json").write_text(json.dumps(listed, indent=1, sort_keys=True) + "\n")


COMMAND = Command("fetch-github", "Save the orgs' repository custom properties and repository lists with `gh api` (GET only)", arguments, run, __doc__)
