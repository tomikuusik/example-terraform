"""Grab raw GitHub data: the repository custom property values of every org listed in
bootstrap.yaml (github.orgs). Read-only. No interpretation happens here;
tools/transform/github_properties.py parses the files.

  uv run python -m tools.fetch.github                 # orgs from bootstrap.yaml
  uv run python -m tools.fetch.github --org my-org    # one org

Calls GET <api_url>/orgs/<org>/properties/values (all pages) and writes the response
unchanged - a list of {repository_name, repository_full_name, properties: [{property_name,
value}]} - to <out>/<org>.json. Token: GITHUB_TOKEN (.mise.local.toml), else `gh auth token`; it needs read
access to the org's custom properties.
"""

import argparse
import json
import os
import subprocess
from pathlib import Path

from tools.lib.common import ReadOnlySession, load_yaml

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG = {
    "settings": "bootstrap.yaml",
    "out": ".bootstrap/raw/github",
    "api_url": "https://api.github.com",  # bootstrap.yaml github.api_url wins (GitHub Enterprise: https://<host>/api/v3)
}


def github_token() -> str:
    if token := os.environ.get("GITHUB_TOKEN"):
        return token
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        raise SystemExit("No GitHub token: set GITHUB_TOKEN in .mise.local.toml or log in with `gh auth login`") from None


def fetch_org(session: ReadOnlySession, api_url: str, org: str) -> list[dict]:
    url, items = f"{api_url.rstrip('/')}/orgs/{org}/properties/values?per_page=100", []
    while url:
        r = session.get(url, timeout=60)
        r.raise_for_status()
        items += r.json()
        url = r.links.get("next", {}).get("url")
    return items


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
    session = ReadOnlySession()  # GET only - refuses any write
    session.headers |= {"Authorization": f"Bearer {github_token()}", "Accept": "application/vnd.github+json",
                        "X-GitHub-Api-Version": "2022-11-28"}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for org in orgs:
        items = fetch_org(session, gh.get("api_url") or CONFIG["api_url"], org)
        (out / f"{org}.json").write_text(json.dumps(items, indent=1, sort_keys=True) + "\n")
        print(f"{org}: {len(items)} repositories -> {out / f'{org}.json'}")


if __name__ == "__main__":
    main()
