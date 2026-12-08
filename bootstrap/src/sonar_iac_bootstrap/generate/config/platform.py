"""Instance-wide data: gates, profiles, DevOps integrations, settings, the default
permission template, applications and portfolios."""

import re
import sys
from pathlib import Path

from sonar_iac.common import Json
from sonar_iac_bootstrap.generate.config.context import PROJECT_PERMISSIONS, V2_ONLY_SETTINGS, Converter, slug, webhook
from sonar_iac_bootstrap.lib.snapshot import split_settings


def gates(c: Converter) -> dict[str, str]:
    """Managed gate name -> slug."""
    names = {}
    for g in sorted(c.snap["quality_gates.json"], key=lambda g: g["name"]):
        if g.get("isBuiltIn"):
            continue
        path = c.free(f"data/quality_gates/{slug(g['name'])}", "-")
        s = Path(path).stem
        if s != slug(g["name"]):
            c.note("File names", f"gate '{g['name']}': {path} (slug taken by another gate)")
        names[g["name"]] = s
        data = {"name": g["name"], "is_default": bool(g.get("isDefault")),
                # Sorted by metric: the provider reads conditions back in that order.
                "conditions": [{"metric": x["metric"], "op": x["op"], "threshold": x["error"]}
                               for x in sorted(g["conditions"], key=lambda x: x["metric"])]}
        for who in editor_names(g):
            c.note("Not managed", f"gate '{g['name']}' editor {who} - gates are code; remove it in the UI")
        c.emit(path, data, "quality_gate")
    return names


def editor_names(obj: Json) -> list[str]:
    return [f"group {x}" for x in editors(obj).get("groups", [])] + [f"user {x}" for x in editors(obj).get("users", [])]


def editors(obj: Json) -> Json:
    out = {}
    if groups := sorted(x["name"] for x in obj.get("groups") or []):
        out["groups"] = groups
    if users := sorted(x["login"] for x in obj.get("users") or []):
        out["users"] = users
    return out


def profile_rules(p: Json, by_key: dict[str, Json]) -> Json | None:
    """The profile's rules relative to its parent, as its file holds them (SQ-68): what it activates or overrides,
    with severity / params only where they differ from the rule's default, and the parent rules it deactivates.
    None when the raw data has no active rules (fetched before SQ-68)."""
    if "active_rules" not in p:
        return None
    own = p["active_rules"]
    activate = {}
    for rule, a in sorted(own.items()):
        if a["inherit"] == "INHERITED":
            continue
        entry: Json = {}
        if a["severity"] != a["default_severity"]:
            entry["severity"] = a["severity"]
        if params := {k: v for k, v in a["params"].items() if v != a["default_params"].get(k)}:
            entry["params"] = params
        activate[rule] = entry
    parent = by_key.get(p.get("parentKey") or "", {}).get("active_rules", {})
    out: Json = {}
    if activate:
        out["activate"] = activate
    if deactivate := sorted(set(parent) - set(own)):
        out["deactivate"] = deactivate
    return out


def profiles(c: Converter) -> dict[tuple[str, str], str]:
    """(language, managed profile name) -> slug."""
    c.note("Not managed", "custom rules - made in the UI; a profile activates them by key")
    by_key = {p["key"]: p for p in c.snap["quality_profiles.json"]}
    names = {}
    for p in sorted(c.snap["quality_profiles.json"], key=lambda p: (p["language"], p["name"])):
        if p["isBuiltIn"]:
            continue
        path = c.free(f"data/quality_profiles/{p['language']}/{slug(p['name'])}", "-")
        s = Path(path).stem
        if s != slug(p["name"]):
            c.note("File names", f"profile '{p['name']}' ({p['language']}): {path} (slug taken by another profile)")
        names[(p["language"], p["name"])] = s
        data = {"name": p["name"], "language": p["language"]}
        if p.get("parentName"):
            data["parent"] = p["parentName"]
        data["is_default"] = bool(p["isDefault"])
        if eds := editors(p):
            data["editors"] = eds
        rules = profile_rules(p, by_key)
        if rules is None:
            c.note("Not managed", f"rules of profile '{p['name']}' ({p['language']}) - the raw data has none: fetch again")
        elif rules:
            data["rules"] = rules
        c.emit(path, data, "quality_profile")
    return names


def alm(c: Converter) -> None:
    alms = {}
    for kind, items in c.snap["alm.json"].items():
        for a in items:
            if kind != "github":
                c.note("Not managed", f"DevOps integration {a['key']} ({kind}) - only GitHub is supported")
            elif not c.cfg["manage_alm"]:
                alms[a["key"]] = {"managed": False}
                c.note("Not managed", f"GitHub integration {a['key']} - key-only (manage_alm is false); its bindings are managed")
            else:
                alms[a["key"]] = {"url": a.get("url", ""), "app_id": a.get("appId"), "client_id": a.get("clientId")}
                c.note("Secrets to provide", f"TF_VAR_alm_secrets[\"{a['key']}\"] (client_secret, private_key, webhook_secret)")
    c.tfvars["alm"] = alms


def instance(c: Converter) -> None:
    inst = c.snap["instance.json"]
    managed = []
    for s in inst["settings"]:
        if s.get("inherited") or s["key"] in c.cfg["skip_settings"]:
            continue
        if s["key"] in V2_ONLY_SETTINGS:
            c.note("Not managed", f"global setting {s['key']}: only settable through API v2 (the provider uses v1)")
        elif not re.match(r"^(sonar|provisioning)\.", s["key"]):
            c.note("Not managed", f"global setting {s['key']}: key outside sonar.* / provisioning.*")
        else:
            managed.append(s)
    kinds, unknown = split_settings(managed)
    for k in unknown:
        c.note("Not managed", f"global setting {k}: no value, values or fieldValues")
    data: Json = {"settings": kinds.pop("settings", {}), **kinds}
    for key in sorted(k for k in inst.get("secured_set", []) if k in c.cfg["skip_settings"]):
        c.note("Not managed", f"secured setting {key}: in skip_settings, stays as it is in SonarQube")
    if secured := sorted(k for k in inst.get("secured_set", []) if k not in c.cfg["skip_settings"]):
        data["secured_setting_keys"] = secured
    for key in secured:
        c.note("Secrets to provide", f"TF_VAR_secured_settings[\"{key}\"] - the API never returns the value")
    if ncp := inst.get("new_code_period"):
        data["new_code_period"] = {k: ncp[k] for k in ("type", "value") if ncp.get(k)}
    for p in sorted(inst.get("plugins", []), key=lambda p: p["key"]):
        c.note("Not managed", f"plugin {p['key']} - part of the server deployment")
    for w in inst.get("webhooks", []):
        c.note("Not managed", f"global {webhook(w)}")
    c.tfvars.update(data)


def conventions(c: Converter) -> tuple[str, dict[str, str]]:
    """Default project template name, standard groups (group -> set name)."""
    perms = c.snap["permissions.json"]
    tid = next((d["templateId"] for d in perms["defaults"] if d["qualifier"] == "TRK"), None)
    tpl = next((t for t in perms["templates"] if t["id"] == tid), None)
    if tpl is None:
        sys.exit(f"no default permission template for projects (TRK) in permissions.json (default id: {tid}) - set one in SonarQube and fetch again")
    standard = {}
    for g in tpl["groups"]:
        if g["name"] in c.cfg["ignore_groups"]:
            c.note("Not managed", f"template '{tpl['name']}': group {g['name']} ({', '.join(g['permissions'])})")
        elif not set(g["permissions"]) & set(PROJECT_PERMISSIONS):
            c.note("Not managed", f"template '{tpl['name']}': group {g['name']} ({', '.join(g['permissions'])}) - the API never grants it")
        else:
            standard[g["name"]] = c.set_name(g["permissions"])
            if dropped := sorted(set(g["permissions"]) - set(PROJECT_PERMISSIONS)):
                c.note("Not managed", f"template '{tpl['name']}': group {g['name']} {', '.join(dropped)} - the API never grants it")
    for u in tpl["users"]:
        c.note("Not managed", f"template '{tpl['name']}': user {u['login']} ({', '.join(u['permissions'])}) - templates only grant to groups here")
    c.creator_perms = {x["key"] for x in tpl.get("permissions", []) if x.get("withProjectCreator")}
    if c.creator_perms:
        c.note("Not managed", f"template '{tpl['name']}': project creator gets {', '.join(sorted(c.creator_perms))} - "
                  "these per-project creator grants are left as they are")
    if tpl.get("projectKeyPattern"):
        c.note("Not managed", f"template '{tpl['name']}': projectKeyPattern {tpl['projectKeyPattern']}")
    for t in perms["templates"]:
        if t["id"] != tid:
            c.note("Not managed", f"permission template '{t['name']}' (only the default one is modelled)")
            if t.get("projectKeyPattern"):
                c.note("Check before the apply", f"template '{t['name']}' has projectKeyPattern {t['projectKeyPattern']}: it, not the default "
                       "template, applies to new projects whose key matches - the token's user may lose Browse on them (README: SONAR_TOKEN)")
    glob = perms.get("global", {})
    for g in glob.get("groups", []):
        c.note("Not managed", f"global permission: group {g['name']} ({', '.join(g['permissions'])})")
    for u in glob.get("users", []):
        c.note("Not managed", f"global permission: user {u['login']} ({', '.join(u['permissions'])})")
    return tpl["name"], standard


def views(c: Converter) -> None:
    for a in c.snap.get("applications.json", []):
        for br in a.get("branches", []):
            if not br.get("isMain"):
                c.note("Not managed", f"application {a['key']}: branch {br['name']}")
        c.emit(f"data/applications/{a['key']}.yaml", {
            "name": a["name"], "description": a.get("description", ""), "visibility": a.get("visibility", "private"),
            "tags": a.get("tags", []), "projects": sorted(p["key"] for p in a.get("projects", []))}, "application")
    for v in c.snap.get("portfolios.json", []):
        data = {"name": v["name"], "description": v.get("desc") or v.get("description") or "",
                "visibility": v.get("visibility", "private"), "selection_mode": v.get("selectionMode", "NONE")}
        if v.get("regexp"):
            data["regexp"] = v["regexp"]
        if v.get("tags"):
            data["tags"] = v["tags"]
        if v.get("selectedProjects"):
            data["projects"] = sorted(x.get("projectKey", x.get("key")) for x in v["selectedProjects"])
        subs = v.get("subViews") or []
        if apps := sorted(s.get("originalKey") or s["key"] for s in subs if s.get("qualifier") == "APP"):
            data["applications"] = apps
        for s in subs:
            if s.get("qualifier") != "APP":
                c.note("Not managed", f"portfolio {v['key']}: sub-portfolio {s.get('name') or s['key']}")
        c.emit(f"data/portfolios/{v['key']}.yaml", data, "portfolio")
