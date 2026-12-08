"""Grab raw SonarQube data: the instance configuration through the Web API, one JSON file
per area. Read-only - nothing is changed on the server. No interpretation happens here;
the transform and generate steps work on these files.

  uv run sonar-iac-bootstrap fetch-sonarqube [--env ENV]   # SONAR_HOST / SONAR_TOKEN (or SONAR_HOST_<ENV> …) from .mise.local.toml

The token needs 'Administer System' and Browse on every project (projects it cannot read
are listed in unreadable.json, bindings it cannot read in unreadable_bindings.json). Secret values are never readable via the
API and so never end up in the snapshot; other setting values may still be sensitive, so
keep .bootstrap/ out of git (it is ignored).
"""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
import truststore

from sonar_iac.command import Command
from sonar_iac.common import Json
from sonar_iac.config import Config
from sonar_iac_bootstrap.lib.sonar import Sonar, log, progress
from sonar_iac_bootstrap.workspace import Workspace

truststore.inject_into_ssl()  # use the OS certificate store (company CA / TLS-inspecting proxy)



def secured_keys_set(api: Sonar) -> list[str]:
    keys = [d["key"] for d in api.get("settings/list_definitions")["definitions"] if d["key"].endswith(".secured")]
    return api.get("settings/values", keys=",".join(keys)).get("setSecuredSettings", []) if keys else []


def export_instance(api: Sonar) -> Json:
    nav = api.get("navigation/global")
    return {
        "host": api.host,
        "version": nav.get("version"),
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "edition": nav.get("edition") or "community",
        "settings": api.get("settings/values")["settings"],
        "secured_set": secured_keys_set(api),
        "new_code_period": api.get_or_none("new_code_periods/show"),
        "plugins": [p for p in api.get("plugins/installed")["plugins"] if p.get("type") != "BUNDLED"],
        "webhooks": (api.get_or_none("webhooks/list") or {}).get("webhooks", []),
    }


def export_permissions(api: Sonar) -> Json:
    d = api.get("permissions/search_templates")
    templates = []
    for t in d["permissionTemplates"]:
        t["groups"] = [g for g in api.pages("permissions/template_groups", "groups", ps=100, templateId=t["id"]) if g.get("permissions")]
        t["users"] = [u for u in api.pages("permissions/template_users", "users", ps=100, templateId=t["id"]) if u.get("permissions")]
        templates.append(t)
    glob = {"groups": [g for g in api.pages("permissions/groups", "groups", ps=100) if g.get("permissions")],
            "users": [u for u in api.pages("permissions/users", "users", ps=100) if u.get("permissions")]}
    return {"templates": templates, "defaults": d.get("defaultTemplates", []), "global": glob}


def export_gates(api: Sonar) -> list[Any]:
    gates = api.get("qualitygates/list")["qualitygates"]
    for g in progress(gates, "quality gates"):
        g["conditions"] = api.get("qualitygates/show", name=g["name"]).get("conditions", [])
        if not g.get("isBuiltIn"):  # built-in gates have no editors (the API answers 400)
            g["groups"] = api.pages("qualitygates/search_groups", "groups", ps=100, gateName=g["name"], selected="selected")
            g["users"] = api.pages("qualitygates/search_users", "users", ps=100, gateName=g["name"], selected="selected")
    return gates


def active_rules(api: Sonar, profile_key: str) -> Json:
    """rule key => {severity, params, inherit, default_severity, default_params} for one profile."""
    out = {}
    p = 1
    while True:
        d = api.get("rules/search", qprofile=profile_key, activation="true", f="actives,severity,params", p=p, ps=500)
        for r in d["rules"]:
            a = next(x for x in d["actives"][r["key"]] if x["qProfile"] == profile_key)
            out[r["key"]] = {
                "severity": a.get("severity"),
                "params": {x["key"]: x["value"] for x in a.get("params", [])},
                "inherit": a.get("inherit", "NONE"),
                "default_severity": r.get("severity"),
                "default_params": {x["key"]: x.get("defaultValue") for x in r.get("params", [])},
            }
        if not d["rules"] or p * 500 >= d.get("paging", {}).get("total", d.get("total", 0)):
            return out
        p += 1


def export_profiles(api: Sonar) -> list[Any]:
    profiles = api.get("qualityprofiles/search")["profiles"]
    # managed profiles' rules, and their parents' (built-in too) to find what a child deactivates
    rules_of = {p["key"] for p in profiles if not p["isBuiltIn"]} | {p["parentKey"] for p in profiles if not p["isBuiltIn"] and p.get("parentKey")}
    for p in progress(profiles, "quality profiles"):
        if not p["isBuiltIn"]:
            q = {"qualityProfile": p["name"], "language": p["language"], "selected": "selected"}
            p["groups"] = api.pages("qualityprofiles/search_groups", "groups", ps=100, **q)
            p["users"] = api.pages("qualityprofiles/search_users", "users", ps=100, **q)
        if p["key"] in rules_of:
            p["active_rules"] = active_rules(api, p["key"])
    return profiles


def export_binding(api: Sonar, key: str) -> Json:
    """{"binding": the binding or None if not bound} or, if the binding can't be read, {"binding_error": ...}."""
    try:
        return {"binding": api.get("alm_settings/get_binding", project=key)}
    except requests.HTTPError as e:
        r = e.response
        if r is None:
            raise
        if r.status_code == 404 and "is not bound" in r.text:  # any other 404 (project gone, no endpoint) is an error
            return {"binding": None}
        return {"binding_error": f"HTTP {r.status_code} {r.text[:200]}"}


def export_project(api: Sonar, key: str) -> Json:
    show = api.get_or_none("components/show", component=key)
    if show is None:
        return {"key": key, "unreadable": True}
    groups = api.pages("permissions/groups", "groups", ps=100, projectKey=key)
    users = api.pages("permissions/users", "users", ps=100, projectKey=key)
    return {
        "key": key,
        "name": show["component"]["name"],
        "visibility": show["component"].get("visibility"),
        "tags": show["component"].get("tags", []),
        "quality_gate": api.get("qualitygates/get_by_project", project=key)["qualityGate"],
        "quality_profiles": [{k: x.get(k) for k in ("key", "name", "language", "isDefault", "isBuiltIn")}
                             for x in api.get("qualityprofiles/search", project=key)["profiles"]],
        "groups": [g for g in groups if g.get("permissions")],
        "users": [u for u in users if u.get("permissions")],
        "settings": [x for x in api.get("settings/values", component=key)["settings"] if not x.get("inherited")],
        "links": api.get("project_links/search", projectKey=key)["links"],
        "branches": [{"name": b["name"], "isMain": b.get("isMain", False)}
                     for b in (api.get_or_none("project_branches/list", project=key) or {}).get("branches", [])],
        "new_code_period": api.get_or_none("new_code_periods/show", project=key),
        "branch_new_code_periods": [x for x in (api.get_or_none("new_code_periods/list", project=key) or {}).get("newCodePeriods", [])
                                    if not x.get("inherited")],
        "webhooks": (api.get_or_none("webhooks/list", project=key) or {}).get("webhooks", []),
    } | export_binding(api, key)


def export_measures(api: Sonar, keys: list[str]) -> list[Json]:
    """Lines of code and issues of every project (none for a project never analyzed), 100 keys per GET."""
    return [m for i in range(0, len(keys), 100)
            for m in api.get("measures/search", projectKeys=",".join(keys[i:i + 100]), metricKeys="ncloc,violations")["measures"]]


def view_keys(api: Sonar, qualifier: str) -> list[str]:
    if api.get_or_none("components/search", qualifiers=qualifier, ps=1) is None:  # edition without this qualifier
        return []
    return [c["key"] for c in api.pages("components/search", "components", qualifiers=qualifier)]


def export_all(api: Sonar, workers: int) -> dict[str, object]:
    # lastAnalysisDate is only in this listing (absent = never analyzed).
    listed = {p["key"]: p.get("lastAnalysisDate") for p in api.pages("projects/search", "components", qualifiers="TRK")}
    keys = list(listed)
    log(f"projects ({len(keys)}, {workers} in parallel)")
    with ThreadPoolExecutor(workers) as pool:
        projects = list(progress(pool.map(lambda k: export_project(api, k) | {"lastAnalysisDate": listed[k]}, keys), "projects", len(keys)))
    areas = {
        "instance.json": lambda: export_instance(api),
        "permissions.json": lambda: export_permissions(api),
        "quality_gates.json": lambda: export_gates(api),
        "quality_profiles.json": lambda: export_profiles(api),
        "alm.json": lambda: api.get_or_none("alm_settings/list_definitions") or {},
        "measures.json": lambda: export_measures(api, keys),
        "applications.json": lambda: [api.get("applications/show", application=k)["application"] for k in view_keys(api, "APP")],
        "portfolios.json": lambda: [api.get("views/show", key=k) for k in view_keys(api, "VW")],
    }
    out = {}
    for name, fetch in areas.items():
        log(name.removesuffix(".json").replace("_", " "))
        out[name] = fetch()
    bad_bindings = {p["key"]: p.pop("binding_error") for p in projects if "binding_error" in p}
    return out | {
        "projects.json": [p for p in projects if not p.get("unreadable")],
        "unreadable.json": [p["key"] for p in projects if p.get("unreadable")],
        "unreadable_bindings.json": bad_bindings,
    }


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--env", help="environment whose instance is read (default: main_environment of the configuration)")
    p.add_argument("--out", help="snapshot directory (default: <bootstrap_dir>/<env>/raw/sonarqube)")
    p.add_argument("--host", help="SonarQube URL (default: SONAR_HOST_<ENV>, else SONAR_HOST)")
    p.add_argument("--workers", type=int, default=8, help="parallel requests (default: %(default)s)")


def run(args: argparse.Namespace, cfg: Config) -> None:
    env = cfg.environment_name(args.env)
    api = Sonar.from_env(env, args.host)
    out = Path(args.out) if args.out else Workspace.of(cfg, env).snapshot
    out.mkdir(parents=True, exist_ok=True)
    snapshot = export_all(api, args.workers)
    for name, data in snapshot.items():
        (out / name).write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    print(f"wrote snapshot of {api.host} to {out}/")


COMMAND = Command("fetch-sonarqube", "Save the raw SonarQube data of an environment (GET only): .bootstrap/<env>/raw/sonarqube/", arguments, run, __doc__)
