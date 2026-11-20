"""Instance-wide data: gates, custom rules, profiles, DevOps integrations, settings, the default
permission template, applications and portfolios (modules/platform, modules/views)."""

import re
from pathlib import Path

from bootstrap.generate.config.context import Converter, slug, webhook
from bootstrap.lib.snapshot import split_settings
from tools.lib.common import Json


def gates(c: Converter) -> dict[str, str]:
    """Managed gate name -> slug."""
    names = {}
    for g in sorted(c.snap["quality_gates.json"], key=lambda g: g["name"]):  # stable winner on a slug clash
        if g.get("isBuiltIn"):
            continue
        path = c.free(f"config/quality_gates/{slug(g['name'])}", "-")
        s = Path(path).stem
        if s != slug(g["name"]):
            c.note("File names", f"gate '{g['name']}': {path} (slug taken by another gate)")
        names[g["name"]] = s
        data = {"name": g["name"], "is_default": bool(g.get("isDefault")),
                # Sorted by metric: the provider reads conditions back in that order.
                "conditions": [{"metric": x["metric"], "op": x["op"], "threshold": x["error"]}
                               for x in sorted(g["conditions"], key=lambda x: x["metric"])]}
        if eds := editors(g):
            data["editors"] = eds
        c.emit(path, data, "quality_gate")
    return names


def editors(obj: Json) -> Json:
    out = {}
    if groups := sorted(x["name"] for x in obj.get("groups") or []):
        out["groups"] = groups
    if users := sorted(x["login"] for x in obj.get("users") or []):
        out["users"] = users
    return out


def rules(c: Converter) -> set[str]:
    """Custom rules; returns their rule keys."""
    keys = set()
    for r in sorted(c.snap["rules.json"], key=lambda r: r["key"]):
        custom_key = r["key"].split(":", 1)[1]
        if not re.fullmatch(r"[a-z0-9_]+", custom_key):
            c.note("Not managed", f"custom rule {r['key']}: key must be a-z, 0-9, _ (config/rules/ file name)")
            continue
        if f"config/rules/{custom_key}.yaml" in c.files:  # file name = key after ':', shared across languages
            c.note("Not managed", f"custom rule {r['key']}: config/rules/{custom_key}.yaml is taken by a rule of another language")
            continue
        data = {"name": r["name"], "template_key": r["templateKey"], "markdown_description": r.get("mdDesc") or r["name"],
                "severity": r.get("severity"), "type": r.get("type"), "status": r.get("status")}
        if params := {p["key"]: p["defaultValue"] for p in r.get("params", []) if p.get("defaultValue") is not None}:
            data["params"] = params
        c.emit(f"config/rules/{custom_key}.yaml", {k: v for k, v in data.items() if v is not None}, "rule")
        keys.add(r["key"])
    return keys


def profiles(c: Converter, custom_rules: set[str]) -> dict[tuple[str, str], str]:
    """(language, managed profile name) -> slug."""
    by_key = {p["key"]: p for p in c.snap["quality_profiles.json"]}
    names = {}
    for p in sorted(by_key.values(), key=lambda p: (p["language"], p["name"])):
        if p["isBuiltIn"]:
            continue
        path = c.free(f"config/quality_profiles/{p['language']}/{slug(p['name'])}", "-")
        s = Path(path).stem
        if s != slug(p["name"]):
            c.note("File names", f"profile '{p['name']}' ({p['language']}): {path} (slug taken by another profile)")
        names[(p["language"], p["name"])] = s
        own = p.get("active_rules", {})
        parent = by_key.get(p.get("parentKey") or "", {}).get("active_rules", {})
        activate = {}
        for rule, a in sorted(own.items()):
            if a["inherit"] == "INHERITED":
                continue
            entry = {}
            if a["severity"] != a["default_severity"] and rule not in custom_rules:
                entry["severity"] = a["severity"]
            if rule not in custom_rules and (params := {k: v for k, v in a["params"].items() if v != a["default_params"].get(k)}):
                entry["params"] = params
            activate[rule] = entry
        data = {"name": p["name"], "language": p["language"]}
        if p.get("parentName"):
            data["parent"] = p["parentName"]
        data["is_default"] = bool(p["isDefault"])
        data["rules"] = {"activate": activate, "deactivate": sorted(set(parent) - set(own))}
        if eds := editors(p):
            data["editors"] = eds
        c.emit(path, data, "quality_profile")
    return names


def alm(c: Converter) -> None:
    for kind, items in c.snap["alm.json"].items():
        for a in items:
            if kind != "github":
                c.note("Not managed", f"DevOps integration {a['key']} ({kind}) - only GitHub is supported")
            elif not c.cfg["manage_alm"]:
                c.note("Not managed", f"GitHub integration {a['key']} - manage_alm is false")
            else:
                c.emit(f"config/alm/{a['key']}.yaml", {"url": a.get("url", ""), "app_id": a.get("appId"), "client_id": a.get("clientId")}, "alm")
                c.note("Secrets to provide", f"TF_VAR_alm_secrets[\"{a['key']}\"] (client_secret, private_key, webhook_secret)")


def instance(c: Converter) -> None:
    inst = c.snap["instance.json"]
    managed = []
    for s in inst["settings"]:
        if s.get("inherited") or s["key"] in c.cfg["skip_settings"]:
            continue
        if not re.match(r"^(sonar|provisioning)\.", s["key"]):
            c.note("Not managed", f"global setting {s['key']}: key outside sonar.* / provisioning.*")
        else:
            managed.append(s)
    kinds, unknown = split_settings(managed)
    for k in unknown:
        c.note("Not managed", f"global setting {k}: no value, values or fieldValues")
    data = {"settings": kinds.pop("settings", {}), **kinds, "secured_settings": sorted(inst.get("secured_set", []))}
    for key in data["secured_settings"]:
        c.note("Secrets to provide", f"TF_VAR_secured_settings[\"{key}\"] - the API never returns the value")
    if ncp := inst.get("new_code_period"):
        data["new_code_period"] = {k: ncp[k] for k in ("type", "value") if ncp.get(k)}
    if plugins := sorted(p["key"] for p in inst.get("plugins", [])):
        data["plugins"] = plugins
    for w in inst.get("webhooks", []):
        c.note("Not managed", f"global {webhook(w)}")
    c.emit("config/instance.yaml", data, "instance")


def conventions(c: Converter) -> tuple[str, dict[str, str]]:
    """Default project template name, standard groups (group -> set name)."""
    perms = c.snap["permissions.json"]
    tid = next((d["templateId"] for d in perms["defaults"] if d["qualifier"] == "TRK"), None)
    tpl = next(t for t in perms["templates"] if t["id"] == tid)
    standard = {}
    for g in tpl["groups"]:
        if g["name"] in c.cfg["ignore_groups"]:
            c.note("Not managed", f"template '{tpl['name']}': group {g['name']} ({', '.join(g['permissions'])})")
        else:
            standard[g["name"]] = c.set_name(g["permissions"])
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
        c.emit(f"config/applications/{a['key']}.yaml", {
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
        if v.get("subViews"):
            c.note("Not managed", f"portfolio {v['key']}: sub-portfolios")
        c.emit(f"config/portfolios/{v['key']}.yaml", data, "portfolio")
