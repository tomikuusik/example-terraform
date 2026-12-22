"""The platform data: gates, profiles, permission templates, settings, portfolios and applications."""

from pathlib import Path

from sonar_iac_bootstrap.sonar import Json, Sonar
from sonar_iac_bootstrap.write import Output

PERMISSIONS = {"admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"}
NOT_STORED = {"sonar.core.id", "sonar.core.startTime", "sonar.core.serverBaseURL"}
API_V2_ONLY = "sonar.multi-quality-mode.enabled"
PER_ENVIRONMENT = "sonar.auth."
SETTING_FIELDS = {"value": "value", "values": "values", "fieldValues": "field_values"}


def quality_gates(api: Sonar) -> Json:
    gates: Json = {}
    for gate in api.get("qualitygates/list")["qualitygates"]:
        if gate.get("isBuiltIn"):
            continue
        entry: Json = {"is_default": bool(gate.get("isDefault"))}
        conditions = api.get("qualitygates/show", name=gate["name"]).get("conditions", [])
        if conditions:
            entry["conditions"] = {c["metric"]: {"op": c["op"], "threshold": c["error"]} for c in conditions}
        gates[gate["name"]] = entry
    return gates


def quality_profiles(api: Sonar) -> Json:
    """Language => name => profile. The rules of a profile are not exported: they stay in SonarQube."""
    result: Json = {}
    for p in api.get("qualityprofiles/search")["profiles"]:
        if p["isBuiltIn"]:
            continue
        entry: Json = {"is_default": bool(p["isDefault"])}
        if p.get("parentName"):
            entry["parent"] = p["parentName"]
        who = {"qualityProfile": p["name"], "language": p["language"], "selected": "selected"}
        names = {"groups": sorted(g["name"] for g in api.pages("qualityprofiles/search_groups", "groups", ps=100, **who)),
                 "users": sorted(u["login"] for u in api.pages("qualityprofiles/search_users", "users", ps=100, **who))}
        if editors := {kind: found for kind, found in names.items() if found}:
            entry["editors"] = editors
        result.setdefault(p["language"], {})[p["name"]] = entry
    return result


def permission_templates(api: Sonar, out: Output) -> Json:
    found = api.get("permissions/search_templates")
    default = next((d["templateId"] for d in found.get("defaultTemplates", []) if d["qualifier"] == "TRK"), None)
    templates: Json = {}
    for t in found["permissionTemplates"]:
        entry: Json = {}
        if t.get("description"):
            entry["description"] = t["description"]
        if t.get("projectKeyPattern"):
            entry["project_key_pattern"] = t["projectKeyPattern"]
        if t["id"] == default:
            entry["default"] = True
        groups = {}
        for g in api.pages("permissions/template_groups", "groups", ps=100, templateId=t["id"]):
            if g["name"] == "Anyone" and g.get("permissions"):
                out.note("permission template grants", f"{t['name']}: group Anyone")
            elif kept := sorted(set(g.get("permissions", [])) & PERMISSIONS):
                groups[g["name"]] = kept
        if groups:
            entry["groups"] = groups
        for u in api.pages("permissions/template_users", "users", ps=100, templateId=t["id"]):
            if u.get("permissions"):
                out.note("permission template grants", f"{t['name']}: user {u['login']}")
        for p in t.get("permissions", []):
            if p.get("withProjectCreator"):
                out.note("permission template grants", f"{t['name']}: project creator gets {p['key']}")
        templates[t["name"]] = entry
    return templates


def settings(api: Sonar, out: Output) -> Json:
    result: Json = {}
    for s in api.get("settings/values")["settings"]:
        key = s["key"]
        if s.get("inherited") or key in NOT_STORED:
            continue
        field = next((f for f in SETTING_FIELDS if f in s), None)
        if not key.startswith(("sonar.", "provisioning.")):
            out.note("settings", f"{key}: not a sonar. or provisioning. key")
        elif key.startswith(PER_ENVIRONMENT):
            out.note("settings of one environment", f"{key}: set it in environments/<env>/platform/main.tf")
        elif key == API_V2_ONLY or field is None:
            out.note("settings", f"{key}: " + ("only settable through API v2" if field else "no value"))
        else:
            result[key] = {SETTING_FIELDS[field]: s[field]}
    secured_keys = [d["key"] for d in api.get("settings/list_definitions")["definitions"] if d["key"].endswith(".secured")]
    secured = api.get("settings/values", keys=",".join(secured_keys)).get("setSecuredSettings", []) if secured_keys else []
    period = api.get_or_none("new_code_periods/show")
    return {"settings": result, "secured_settings": sorted(secured),
            "new_code_period": {k: period[k] for k in ("type", "value") if period.get(k)} if period else None}


def view_keys(api: Sonar, qualifier: str) -> list[str]:
    """The keys of every portfolio (VW) or application (APP); none on an edition without them."""
    if api.get_or_none("components/search", qualifiers=qualifier, ps=1) is None:
        return []
    return sorted(c["key"] for c in api.pages("components/search", "components", qualifiers=qualifier))


def portfolios(api: Sonar, out: Output) -> Json:
    """Every portfolio but the team-<team> ones: data/projects derives those from the team folders."""
    derived = {f"team-{team}" for team in out.team_folders()}
    result: Json = {}
    for key in view_keys(api, "VW"):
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


def applications(api: Sonar) -> Json:
    result: Json = {}
    for key in view_keys(api, "APP"):
        a = api.get("applications/show", application=key)["application"]
        result[key] = {"name": a["name"], "description": a.get("description", ""), "visibility": a.get("visibility", "private"),
                       "tags": a.get("tags", []), "projects": sorted(p["key"] for p in a.get("projects", []))}
    return result


def adopt(api: Sonar) -> tuple[Json, Json]:
    """What exists on the instance: the platform adopt file, and the applications and portfolios of the projects adopt file."""
    profiles = api.get("qualityprofiles/search")["profiles"]
    platform: Json = {
        "quality_gates": sorted(g["name"] for g in api.get("qualitygates/list")["qualitygates"] if not g.get("isBuiltIn")),
        "quality_profiles": {f"{p['language']}/{p['name']}": p["key"] for p in profiles if not p["isBuiltIn"]},
        "permission_templates": {t["name"]: t["id"] for t in api.get("permissions/search_templates")["permissionTemplates"]},
    }
    return platform, {"applications": view_keys(api, "APP"), "portfolios": view_keys(api, "VW")}


def run(api: Sonar, out: Output, env_dir: Path, adopt_only: bool) -> None:
    found, views_found = adopt(api)
    out.adopt(env_dir / "projects" / "adopt.auto.tfvars.json", **views_found)
    out.put(env_dir / "platform" / "adopt.auto.tfvars.json", {"adopt": found}, "adopt files")
    if adopt_only:
        return
    generated = out.root / "data" / "platform" / "generated"
    gates, profiles, templates = quality_gates(api), quality_profiles(api), permission_templates(api, out)
    values, views, apps_data = settings(api, out), portfolios(api, out), applications(api)
    out.put(generated / "quality_gates.json", gates, "quality gates", len(gates))
    out.put(generated / "quality_profiles.json", profiles, "quality profiles", sum(map(len, profiles.values())))
    out.put(generated / "permission_templates.json", templates, "permission templates", len(templates))
    out.put(generated / "settings.json", values, "settings", len(values["settings"]))
    out.put(out.projects_dir / "generated" / "portfolios.json", views, "portfolios", len(views))
    out.put(out.projects_dir / "generated" / "applications.json", apps_data, "applications", len(apps_data))
