"""Grab raw GitHub data with the `gh` CLI: the repository custom property values of every
org listed in bootstrap.yaml (github.orgs). Read-only. No interpretation happens here;
bootstrap/transform/github_properties.py parses the files.

  uv run python -m bootstrap.fetch.github                 # orgs from bootstrap.yaml
  uv run python -m bootstrap.fetch.github --org my-org    # one org

Runs `gh api --method GET --paginate --jq '.[]' orgs/<org>/properties/values` and writes the
response unchanged (all pages joined) - a list of {repository_name, repository_full_name,
properties: [{property_name, value}]} - to <out>/<org>.json.
Authentication is gh's own: `gh auth login`, or GH_TOKEN / GITHUB_TOKEN (GitHub
Enterprise: GH_ENTERPRISE_TOKEN) in .mise.local.toml. The token needs read access to the
org's custom properties.
"""

import argparse
import json
import subprocess
from pathlib import Path

from bootstrap.lib.sonar import log
from tools.lib.common import Json, load_yaml

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG: Json = {
    "settings": "bootstrap/bootstrap.yaml",
    "out": ".bootstrap/raw/github",
    "host": "github.com",  # bootstrap.yaml github.host wins (GitHub Enterprise: your host name)
}


def gh_command(org: str, host: str) -> list[str]:
    """--method GET is explicit: gh switches to POST when fields are given, never here."""
    return ["gh", "api", "--method", "GET", "--hostname", host, "--paginate", "--jq", ".[]",
            "-H", "X-GitHub-Api-Version: 2022-11-28", f"orgs/{org}/properties/values?per_page=100"]


def fetch_org(org: str, host: str) -> list[Json]:
    try:
        r = subprocess.run(gh_command(org, host), capture_output=True, text=True, check=True)
    except FileNotFoundError:
        raise SystemExit("`gh` not found - install the GitHub CLI (https://cli.github.com)") from None
    except subprocess.CalledProcessError as e:
        raise SystemExit(f"gh api failed for org {org}: {e.stderr.strip()}") from None
    return [json.loads(line) for line in r.stdout.splitlines() if line]  # --jq '.[]': one repo per line


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--settings", default=CONFIG["settings"], help="settings file with github.orgs (default: %(default)s)")
    p.add_argument("--org", action="append", help="org to fetch (repeatable; default: github.orgs from the settings)")
    p.add_argument("--out", default=CONFIG["out"], help="output directory (default: %(default)s)")
    args = p.parse_args()
    gh = load_yaml(Path(args.settings)).get("github", {})
    orgs = args.org or gh.get("orgs") or []
    if not orgs:
        raise SystemExit(f"no orgs: set github.orgs in {args.settings} or pass --org")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for i, org in enumerate(orgs, 1):
        log(f"github org {org} ({i}/{len(orgs)}) ...")
        repos = fetch_org(org, gh.get("host") or CONFIG["host"])
        (out / f"{org}.json").write_text(json.dumps(repos, indent=1, sort_keys=True) + "\n")
        print(f"{org}: {len(repos)} repositories -> {out / f'{org}.json'}")


if __name__ == "__main__":
    main()
