"""The quality gates, permission templates and settings."""

from sonar_iac_bootstrap.sonar import Json, Sonar
from sonar_iac_bootstrap.write import Output

PERMISSIONS = {"admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"}
NOT_STORED = {"sonar.core.id", "sonar.core.startTime", "sonar.core.serverBaseURL"}
API_V2_ONLY = "sonar.multi-quality-mode.enabled"
PER_ENVIRONMENT = "sonar.auth."
SETTING_FIELDS = {"value": "value", "values": "values", "fieldValues": "field_values"}


def find_quality_gates(api: Sonar) -> Json:
    return {g["name"]: g for g in api.get("qualitygates/list")["qualitygates"] if not g.get("isBuiltIn")}


def quality_gates(api: Sonar, out: Output, found: Json) -> Json:
    gates: Json = {}
    for name, gate in found.items():
        entry: Json = {"is_default": bool(gate.get("isDefault"))}
        conditions = api.get("qualitygates/show", name=name).get("conditions", [])
        if conditions:
            entry["conditions"] = {c["metric"]: {"op": c["op"], "threshold": c["error"]} for c in conditions}
        gates[name] = entry
    return gates


def find_permission_templates(api: Sonar) -> Json:
    listed = api.get("permissions/search_templates")
    defaults = {d["templateId"] for d in listed.get("defaultTemplates", []) if d["qualifier"] == "TRK"}
    return {t["name"]: t | {"default": t["id"] in defaults} for t in listed["permissionTemplates"]}


def permission_templates(api: Sonar, out: Output, found: Json) -> Json:
    templates: Json = {}
    for t in found.values():
        entry: Json = {}
        if t.get("description"):
            entry["description"] = t["description"]
        if t.get("projectKeyPattern"):
            entry["project_key_pattern"] = t["projectKeyPattern"]
        if t["default"]:
            entry["default"] = True
        groups = {}
        for g in api.pages("permissions/template_groups", "groups", ps=100, templateId=t["id"]):
            if g["name"] == "Anyone" and g.get("permissions"):
                out.note("permission template grants", f"{t['name']}: group Anyone")
                continue
            granted = set(g.get("permissions", []))
            for other in sorted(granted - PERMISSIONS):
                out.note("permission template grants", f"{t['name']}: group {g['name']} gets {other}")
            if kept := sorted(granted & PERMISSIONS):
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
            out.note("settings of one environment", f"{key}: set it in environments/<env>/locals.tf")
        elif key == API_V2_ONLY or field is None:
            out.note("settings", f"{key}: " + ("only settable through API v2" if field else "no value"))
        else:
            result[key] = {SETTING_FIELDS[field]: s[field]}
    secured_keys = [d["key"] for d in api.get("settings/list_definitions")["definitions"] if d["key"].endswith(".secured")]
    secured = api.get("settings/values", keys=",".join(secured_keys)).get("setSecuredSettings", []) if secured_keys else []
    period = api.get_or_none("new_code_periods/show")
    return {"settings": result, "secured_settings": sorted(secured),
            "new_code_period": {k: period[k] for k in ("type", "value") if period.get(k)} if period else None}
