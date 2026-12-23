"""The project files: one SonarQube project into the JSON of its file in a team folder."""

import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import requests

from sonar_iac_bootstrap import github
from sonar_iac_bootstrap.sonar import Json, Sonar, log
from sonar_iac_bootstrap.write import Output, load

Note = Callable[[str, str], None]
WORKERS = 8
BY_HAND = ("access", "links", "new_code_days", "permissions", "webhooks")  # attributes of a project file that the bootstrap does not read
TAG = re.compile(r"^[a-z0-9+#.-]+$")
REPOSITORY = re.compile(r"^[^/]+/[^/]+$")


def project_keys(api: Sonar) -> list[str]:
    return sorted(c["key"] for c in api.pages("projects/search", "components", qualifiers="TRK"))


def binding(api: Sonar, key: str) -> Json | None:
    """The project's DevOps binding; None when it has none. Any other failure is an error."""
    try:
        return api.get("alm_settings/get_binding", project=key)
    except requests.HTTPError as error:
        if error.response is not None and error.response.status_code == 404 and "is not bound" in error.response.text:
            return None
        raise


def read_project(api: Sonar, key: str) -> Json | None:
    """What one project's file needs; None when the token cannot read the project."""
    shown = api.get_or_none("components/show", component=key)
    if shown is None:
        return None
    return {"component": shown["component"],
            "gate": api.get("qualitygates/get_by_project", project=key)["qualityGate"],
            "profiles": api.get("qualityprofiles/search", project=key)["profiles"],
            "binding": binding(api, key)}


def read_projects(api: Sonar, keys: list[str]) -> dict[str, Json]:
    """Every project, in parallel. A project that cannot be read stops the run, with all such keys listed."""
    with ThreadPoolExecutor(WORKERS) as pool:
        raw = dict(zip(keys, pool.map(lambda key: read_project(api, key), keys), strict=True))
    if unreadable := [key for key, found in raw.items() if found is None]:
        raise SystemExit(f"{len(unreadable)} project(s) that do not exist or that the token cannot read, nothing written: " + ", ".join(unreadable))
    return {key: found for key, found in raw.items() if found is not None}


def project_file(raw: Json, teams: set[str], built_in_gates: set[str], note: Note) -> Json:
    """The JSON of a project file, with only values that teams/_schema accepts; what it cannot hold goes to `note`.
    The tag team-<team> of every team folder is left out: teams/ adds the one of the project's folder."""
    component = raw["component"]
    key = component["key"]
    data: Json = {"key": key, "name": component["name"]}
    if component.get("visibility") == "public":
        data["visibility"] = "public"
    tags = set(component.get("tags", [])) - {f"team-{team}" for team in teams}
    for tag in sorted(tag for tag in tags if not TAG.match(tag)):
        note("tag the data cannot hold", f"{key}: {tag}")
    if kept := sorted(tag for tag in tags if TAG.match(tag)):
        data["tags"] = kept
    gate = raw["gate"]["name"]
    if not raw["gate"].get("default"):
        if "/" in gate:
            note("gate with / in its name", f"{key}: {gate}")
        elif gate in built_in_gates:
            note("built-in gate assigned", f"{key}: {gate}")
        else:
            data["gate"] = gate
    for profile in raw["profiles"]:
        if profile["isDefault"]:
            continue
        if "/" in profile["name"]:
            note("profile with / in its name", f"{key}: {profile['language']}/{profile['name']}")
        elif profile["isBuiltIn"]:
            note("built-in profile assigned", f"{key}: {profile['language']}/{profile['name']}")
        else:
            data.setdefault("profiles", {})[profile["language"]] = profile["name"]
    if b := raw["binding"]:
        if b.get("alm") != "github":
            note("binding that is not GitHub", f"{key}: {b.get('alm')} {b.get('key')}")
        elif not REPOSITORY.match(b.get("repository") or ""):
            note("binding without <organization>/<repository>", f"{key}: {b.get('repository')}")
        else:
            data["alm"], data["repo"] = b["key"], b["repository"]
            if b.get("monorepo"):
                data["monorepo"] = True
            if b.get("summaryCommentEnabled") is False:
                data["summary_comment_enabled"] = False
    return data


def run(api: Sonar, out: Output, keys: list[str], team: str | None, adopt_only: bool, repositories: dict[str, Json] | None) -> None:
    """Without keys every project, and the adopt list is replaced; the named projects are added to it."""
    listed = project_keys(api)
    if missing := sorted(set(keys) - set(listed)):
        raise SystemExit(f"projects that the instance does not have, nothing written: {', '.join(missing)}")
    chosen = keys or listed
    out.adopt("projects", sorted(chosen), add=bool(keys))
    if adopt_only:
        return
    if team is None and (new := [key for key in chosen if key not in out.held]):
        raise SystemExit(f"{len(new)} project(s) that no team folder holds, such as {new[0]}: pass --team TEAM")
    log(f"reading {len(chosen)} project(s)")
    raw = read_projects(api, chosen)
    built_in = {g["name"] for g in api.get("qualitygates/list")["qualitygates"] if g.get("isBuiltIn")}
    placed = github.place(out, {key: github.bound_to(found["binding"]) for key, found in raw.items()}, repositories) if repositories is not None else {}
    teams = set(out.team_folders()) | set(placed.values()) | ({team} if team else set())
    for key, found in raw.items():
        path = out.place(key, placed.get(key, team))
        written = load(path) if path.is_file() else {}
        # What the project leaves out would come from the defaults of its team: null says that it is as usual.
        usual = {name: None for name in out.team_defaults(path) if name not in BY_HAND}
        out.put(path, usual | {name: written[name] for name in BY_HAND if name in written} | project_file(found, teams, built_in, out.note), "projects")
