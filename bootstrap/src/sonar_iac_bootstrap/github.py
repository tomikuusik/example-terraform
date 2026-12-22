"""The custom properties of the GitHub repositories: which repository a project belongs to, and so which team."""

import json
import os
import re

import requests

from sonar_iac_bootstrap.sonar import Json, ReadOnlySession
from sonar_iac_bootstrap.write import Output

TEAM_PROPERTY = "service_id"


def api_url() -> str:
    return os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")


def read_repositories(orgs: list[str]) -> dict[str, Json]:
    """<organization>/<repository> => every custom property, as GitHub returns it."""
    token = os.environ.get("GITHUB_TOKEN", "").strip()  # a line break in it would end up in an error text, token included
    if not token:
        raise SystemExit("--github-org needs GITHUB_TOKEN: a token with the organization permission \"Custom properties\" (read)")

    def bearer(request: requests.PreparedRequest) -> requests.PreparedRequest:
        request.headers["Authorization"] = f"Bearer {token}"
        return request

    session = ReadOnlySession()
    session.auth = bearer  # not a session header: requests replaces that with an entry of ~/.netrc
    found: dict[str, Json] = {}
    for org in orgs:
        url = f"{api_url()}/orgs/{org}/properties/values?per_page=100"
        while url:
            if not url.startswith(f"{api_url()}/"):
                raise SystemExit(f"GitHub names a next page on another host, nothing written: {url}")
            response = session.get(url, timeout=60)
            if not response.ok:
                raise SystemExit(f"GitHub answers {response.status_code} for the custom properties of {org}, nothing written: {response.text[:200]}")
            for repository in response.json():
                found[repository["repository_full_name"]] = {p["property_name"]: p["value"] for p in repository["properties"]}
            url = response.links.get("next", {}).get("url", "")
    return found


def bound_to(binding: Json | None) -> str | None:
    """The repository a project is bound to in SonarQube. A binding to anything but the GitHub that is read gives a text
    with a space, which no repository has: such a project must not fall back to its key."""
    if not binding:
        return None
    here = binding.get("alm") == "github" and binding.get("url", api_url()).rstrip("/") == api_url()
    return str(binding.get("repository")) if here else f"{binding.get('repository')} of {binding.get('key')}"


def match(bindings: dict[str, str | None], repositories: dict[str, Json]) -> dict[str, Json]:
    """Project key => its repository: the one it is bound to, else the one whose organization and name are its key.
    A repository that only shares the name may be another team's, so it is a candidate for a person to judge."""
    by_name = {name.lower(): name for name in repositories}
    by_key = {name.lower().replace("/", separator): name for name in repositories for separator in ":_"}
    by_short_name: dict[str, list[str]] = {}
    for name in repositories:
        by_short_name.setdefault(name.lower().split("/")[1], []).append(name)
    found: dict[str, Json] = {}
    for key, bound in bindings.items():
        lower = key.lower()
        if own := by_name.get(bound.lower()) if bound else by_key.get(lower):
            found[key] = {"repository": own}
        elif not bound and (same := [name for part in {lower, re.split("[:_]", lower, maxsplit=1)[-1]} for name in by_short_name.get(part, [])]):
            found[key] = {"candidates": sorted(same)}
    return found


def team_of(properties: Json) -> str | None:
    """s<service_id>. A value that a folder name cannot hold gives None: changed to fit, two owners could share a folder."""
    value = properties.get(TEAM_PROPERTY)
    return f"s{value.lower()}" if isinstance(value, str) and re.fullmatch("[a-z0-9][a-z0-9-]*", value.lower()) else None


def place(out: Output, bindings: dict[str, str | None], repositories: dict[str, Json]) -> dict[str, str]:
    """Add what GitHub says to github.json, and return the team of each project that no team folder holds and GitHub has one for."""
    found = match(bindings, repositories)
    path = out.teams_dir / "generated" / "github.json"
    old = json.loads(path.read_text()) if path.is_file() else {}
    kept = {key: entry for key, entry in old.get("projects", {}).items() if not bindings.get(key)}  # a new binding makes the old entry wrong
    out.put(path, {"projects": kept | found, "repositories": old.get("repositories", {}) | repositories},
            "projects matched to GitHub", sum("repository" in entry for entry in found.values()))
    teams: dict[str, str] = {}
    for key, bound in bindings.items():
        if key in out.held:
            continue
        entry = found.get(key, {})
        if "candidates" in entry:
            out.note("GitHub repository of the same name only", f"{key}: {', '.join(entry['candidates'])}")
        elif not entry:
            out.note("no GitHub repository", f"{key}: bound to {bound}, which is not among the repositories read" if bound else key)
        elif team := team_of(repositories[entry["repository"]]):
            teams[key] = team
        else:
            out.note(f"GitHub repository without a usable {TEAM_PROPERTY}", f"{key}: {entry['repository']}")
    return teams
