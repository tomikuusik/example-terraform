"""Grab raw SonarQube data: the instance configuration through the Web API, one JSON file
per area. Read-only - nothing is changed on the server. No interpretation happens here;
the transform and generate steps work on these files.

  uv run sonar-iac-bootstrap fetch-sonarqube [--env ENV]   # SONAR_HOST / SONAR_TOKEN (or SONAR_HOST_<ENV> …) from .mise.local.toml

The token needs 'Administer System' and Browse on every project (projects it cannot read
are listed in unreadable.json, bindings it cannot read in unreadable_bindings.json). Secret values are never readable via the
API and so never end up in the snapshot; other setting values may still be sensitive, so
keep .bootstrap/ out of git (it is ignored).

With manage_profile_rules: false in the settings (--settings), the active rules of the profiles are not fetched.

Each file is written, atomically, as soon as its area is fetched. After a failure, --skip-existing (or SKIP_EXISTING=1 in
the steps) keeps the files already there and fetches the rest; delete a file to fetch its area again.
"""

import argparse
import json
import os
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
from sonar_iac_bootstrap.settings import settings_for
from sonar_iac_bootstrap.workspace import Workspace

truststore.inject_into_ssl()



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
        if not g.get("isBuiltIn"):
            g["groups"] = api.pages("qualitygates/search_groups", "groups", ps=100, gateName=g["name"], selected="selected")
            g["users"] = api.pages("qualitygates/search_users", "users", ps=100, gateName=g["name"], selected="selected")
    return gates


SEARCH_WINDOW = 10_000


def activation(api: Sonar, rule: Json, listed: Json, profile: Json) -> Json:
    """The rule's activation in the profile: from rules/search, else from rules/show; stops if neither has it."""
    pk = profile["key"]
    found = next((x for x in listed.get(rule["key"], []) if x.get("qProfile") == pk), None)
    if found is not None:
        return found
    shown = api.get("rules/show", key=rule["key"], actives="true").get("actives", [])
    found = next((x for x in shown if x.get("qProfile") == pk), None)
    if found is None:
        raise SystemExit(f"quality profile {profile.get('name')!r} ({profile.get('language')}, key {pk}): rule {rule['key']} is listed "
                         f"active by rules/search but has no activation for the profile in rules/search or in "
                         f"rules/show?key={rule['key']}&actives=true; refusing to drop it")
    return found


def active_rules(api: Sonar, profile: Json) -> Json:
    """rule key => {severity, params, inherit, default_severity, default_params} for one profile."""
    pk = profile["key"]
    out = {}
    p = 1
    while True:
        d = api.get("rules/search", qprofile=pk, activation="true", f="actives,severity,params", p=p, ps=500)
        total = d.get("paging", {}).get("total", d.get("total", 0))
        if total > SEARCH_WINDOW:
            raise SystemExit(f"quality profile {profile.get('name')!r} ({profile.get('language')}, key {pk}) has {total} active rules: "
                             f"rules/search returns at most {SEARCH_WINDOW}")
        for r in d["rules"]:
            a = activation(api, r, d.get("actives") or {}, profile)
            out[r["key"]] = {
                "severity": a.get("severity"),
                "params": {x["key"]: x["value"] for x in a.get("params", [])},
                "inherit": a.get("inherit", "NONE"),
                "default_severity": r.get("severity"),
                "default_params": {x["key"]: x.get("defaultValue") for x in r.get("params", [])},
            }
        if not d["rules"] or p * 500 >= total:
            return out
        p += 1


def export_profiles(api: Sonar, rules: bool = True) -> list[Any]:
    """rules false (manage_profile_rules: false): no rules/search or rules/show, so no active_rules."""
    profiles = api.get("qualityprofiles/search")["profiles"]
    rules_of = {p["key"] for p in profiles if not p["isBuiltIn"]} | {p["parentKey"] for p in profiles if not p["isBuiltIn"] and p.get("parentKey")}
    for p in progress(profiles, "quality profiles"):
        if not p["isBuiltIn"]:
            q = {"qualityProfile": p["name"], "language": p["language"], "selected": "selected"}
            p["groups"] = api.pages("qualityprofiles/search_groups", "groups", ps=100, **q)
            p["users"] = api.pages("qualityprofiles/search_users", "users", ps=100, **q)
        if rules and p["key"] in rules_of:
            p["active_rules"] = active_rules(api, p)
    return profiles


def export_binding(api: Sonar, key: str) -> Json:
    """{"binding": the binding or None if not bound} or, if the binding can't be read, {"binding_error": ...}."""
    try:
        return {"binding": api.get("alm_settings/get_binding", project=key)}
    except requests.HTTPError as e:
        r = e.response
        if r is None:
            raise
        if r.status_code == 404 and "is not bound" in r.text:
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
    if api.get_or_none("components/search", qualifiers=qualifier, ps=1) is None:
        return []
    return [c["key"] for c in api.pages("components/search", "components", qualifiers=qualifier)]


def write_json(path: Path, data: object) -> None:
    """Write through a temporary file and a rename, so a crash never leaves a half file."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    tmp.replace(path)


def export_all(api: Sonar, workers: int, out: Path, skip_existing: bool = False, rules: bool = True) -> None:
    """Fetch every area and write its file as soon as the area is done; with skip_existing, an area whose file exists is kept."""
    def skip(*names: str) -> bool:
        done = skip_existing and all((out / n).exists() for n in names)
        if done:
            log(f"{', '.join(names)} exist, skipped")
        return done

    project_files = ("projects.json", "unreadable.json", "unreadable_bindings.json")
    if skip(*project_files):
        keys = [p["key"] for p in json.loads((out / "projects.json").read_text())] + json.loads((out / "unreadable.json").read_text())
    else:
        listed = {p["key"]: p.get("lastAnalysisDate") for p in api.pages("projects/search", "components", qualifiers="TRK")}
        keys = list(listed)
        log(f"projects ({len(keys)}, {workers} in parallel)")
        with ThreadPoolExecutor(workers) as pool:
            projects = list(progress(pool.map(lambda k: export_project(api, k) | {"lastAnalysisDate": listed[k]}, keys), "projects", len(keys)))
        bad_bindings = {p["key"]: p.pop("binding_error") for p in projects if "binding_error" in p}
        write_json(out / "unreadable.json", [p["key"] for p in projects if p.get("unreadable")])
        write_json(out / "unreadable_bindings.json", bad_bindings)
        write_json(out / "projects.json", [p for p in projects if not p.get("unreadable")])
    areas = {
        "instance.json": lambda: export_instance(api),
        "permissions.json": lambda: export_permissions(api),
        "quality_gates.json": lambda: export_gates(api),
        "quality_profiles.json": lambda: export_profiles(api, rules),
        "alm.json": lambda: api.get_or_none("alm_settings/list_definitions") or {},
        "measures.json": lambda: export_measures(api, keys),
        "applications.json": lambda: [api.get("applications/show", application=k)["application"] for k in view_keys(api, "APP")],
        "portfolios.json": lambda: [api.get("views/show", key=k) for k in view_keys(api, "VW")],
    }
    for name, fetch in areas.items():
        if not skip(name):
            log(name.removesuffix(".json").replace("_", " ") + ("" if rules or name != "quality_profiles.json" else " (active rules not fetched: manage_profile_rules is false)"))
            write_json(out / name, fetch())


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--env", help="environment whose instance is read (default: main_environment of the configuration)")
    p.add_argument("--out", help="snapshot directory (default: <bootstrap_dir>/<env>/raw/sonarqube)")
    p.add_argument("--host", help="SonarQube URL (default: SONAR_HOST_<ENV>, else SONAR_HOST)")
    p.add_argument("--skip-existing", action="store_true", default=bool(os.environ.get("SKIP_EXISTING")),
                   help="keep an area whose file is already in the snapshot directory, to resume a failed fetch (default: $SKIP_EXISTING set)")
    p.add_argument("--settings", help="bootstrap settings, for manage_profile_rules (default: bootstrap_settings of the configuration, bootstrap/bootstrap.yaml)")
    p.add_argument("--workers", type=int, default=8, help="parallel requests (default: %(default)s)")


def run(args: argparse.Namespace, cfg: Config) -> None:
    env = cfg.environment_name(args.env)
    api = Sonar.from_env(env, args.host)
    out = Path(args.out) if args.out else Workspace.of(cfg, env).snapshot
    out.mkdir(parents=True, exist_ok=True)
    export_all(api, args.workers, out, args.skip_existing, settings_for(args.settings, cfg).manage_profile_rules)
    print(f"wrote snapshot of {api.host} to {out}/")


COMMAND = Command("fetch-sonarqube", "Save the raw SonarQube data of an environment (GET only): .bootstrap/<env>/raw/sonarqube/", arguments, run, __doc__)
