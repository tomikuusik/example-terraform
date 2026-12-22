"""The portfolios and applications. An edition without them has none."""

import requests

from sonar_iac_bootstrap.sonar import Json, Sonar
from sonar_iac_bootstrap.write import Output


def find(api: Sonar, qualifier: str) -> Json:
    try:
        api.get("components/search", qualifiers=qualifier, ps=1)
    except requests.HTTPError as error:
        if error.response is not None and error.response.status_code == 400:  # an edition that does not know the qualifier
            return {}
        raise
    return {c["key"]: c for c in api.pages("components/search", "components", qualifiers=qualifier)}


def find_portfolios(api: Sonar) -> Json:
    return find(api, "VW")


def find_applications(api: Sonar) -> Json:
    return find(api, "APP")


def portfolios(api: Sonar, out: Output, found: Json) -> Json:
    """Every portfolio but the team-<team> ones: teams/ derives those from the team folders."""
    derived = {f"team-{team}" for team in out.team_folders()}
    result: Json = {}
    for key in found:
        if key in derived:
            continue
        v = api.get("views/show", key=key)
        entry: Json = {"name": v["name"], "description": v.get("desc") or v.get("description") or "",
                       "visibility": v.get("visibility", "private"), "selection_mode": v.get("selectionMode", "NONE")}
        subs = v.get("subViews") or []
        optional = {"regexp": v.get("regexp"), "tags": v.get("tags"),
                    "projects": sorted(p if isinstance(p, str) else p.get("projectKey", p.get("key")) for p in v.get("selectedProjects") or []),
                    "applications": sorted(s.get("originalKey") or s["key"] for s in subs if s.get("qualifier") == "APP")}
        entry |= {name: value for name, value in optional.items() if value}
        for s in subs:
            if s.get("qualifier") != "APP":
                out.note("sub-portfolios", f"{key}: {s.get('name') or s['key']}")
        result[key] = entry
    return result


def applications(api: Sonar, out: Output, found: Json) -> Json:
    result: Json = {}
    for key in found:
        a = api.get("applications/show", application=key)["application"]
        result[key] = {"name": a["name"], "description": a.get("description", ""), "visibility": a.get("visibility", "private"),
                       "tags": a.get("tags", []), "projects": sorted(p["key"] for p in a.get("projects", []))}
    return result
