"""Instance-wide data: gates, profiles, DevOps integrations, settings, the default
permission template, applications and portfolios."""

import re
import sys
from dataclasses import dataclass
from pathlib import Path

from sonar_iac.common import Json
from sonar_iac_bootstrap.generate.config.model import Model, Report, slug, webhook
from sonar_iac_bootstrap.generate.config.permissions import PROJECT_PERMISSIONS, PermissionSets
from sonar_iac_bootstrap.lib.snapshot import Snapshot, split_settings
from sonar_iac_bootstrap.settings import Settings

V2_ONLY_SETTINGS = ["sonar.multi-quality-mode.enabled"]


@dataclass(frozen=True)
class Conventions:
    """What the default permission template gives every project."""
    template: str
    standard: dict[str, str]
    creator: set[str]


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


class PlatformMapper:
    """The instance-wide part of the snapshot into the model (gates, profiles, views) and the platform data."""

    def __init__(self, snap: Snapshot, settings: Settings, model: Model, report: Report, sets: PermissionSets) -> None:
        self.snap, self.settings, self.model, self.report, self.sets = snap, settings, model, report, sets

    def gates(self) -> dict[str, str]:
        """Managed gate name -> slug."""
        names = {}
        for g in sorted(self.snap["quality_gates.json"], key=lambda g: g["name"]):
            if g.get("isBuiltIn"):
                continue
            path = self.model.free(f"data/quality_gates/{slug(g['name'])}", "-")
            s = Path(path).stem
            if s != slug(g["name"]):
                self.report.note("File names", f"gate '{g['name']}': {path} (slug taken by another gate)")
            names[g["name"]] = s
            data = {"name": g["name"], "is_default": bool(g.get("isDefault")),
                    "conditions": {x["metric"]: {"op": x["op"], "threshold": x["error"]}
                                   for x in sorted(g["conditions"], key=lambda x: x["metric"])}}
            for who in editor_names(g):
                self.report.note("Not managed", f"gate '{g['name']}' editor {who} - gates are code; remove it in the UI")
            self.model.emit(path, data)
        return names

    def profiles(self) -> dict[tuple[str, str], str]:
        """(language, managed profile name) -> slug."""
        self.report.note("Not managed", "custom rules - made in the UI; a profile activates them by key")
        by_key = {p["key"]: p for p in self.snap["quality_profiles.json"]}
        names = {}
        for p in sorted(self.snap["quality_profiles.json"], key=lambda p: (p["language"], p["name"])):
            if p["isBuiltIn"]:
                continue
            path = self.model.free(f"data/quality_profiles/{p['language']}/{slug(p['name'])}", "-")
            s = Path(path).stem
            if s != slug(p["name"]):
                self.report.note("File names", f"profile '{p['name']}' ({p['language']}): {path} (slug taken by another profile)")
            names[(p["language"], p["name"])] = s
            data = {"name": p["name"], "language": p["language"]}
            if p.get("parentName"):
                data["parent"] = p["parentName"]
            data["is_default"] = bool(p["isDefault"])
            if eds := editors(p):
                data["editors"] = eds
            rules = profile_rules(p, by_key) if self.settings.manage_profile_rules else None
            if not self.settings.manage_profile_rules:
                self.report.note("Not managed", f"rules of profile '{p['name']}' ({p['language']}) - manage_profile_rules is false")
            elif rules is None:
                self.report.note("Not managed", f"rules of profile '{p['name']}' ({p['language']}) - the raw data has none: fetch again")
            elif rules:
                data["rules"] = rules
            self.model.emit(path, data)
        return names

    def alm(self) -> Json:
        """The `alm` variable: each GitHub integration, key-only unless manage_alm."""
        alms = {}
        for kind, items in self.snap["alm.json"].items():
            for a in items:
                if kind != "github":
                    self.report.note("Not managed", f"DevOps integration {a['key']} ({kind}) - only GitHub is supported")
                elif not self.settings.manage_alm:
                    alms[a["key"]] = {"managed": False}
                    self.report.note("Not managed", f"GitHub integration {a['key']} - key-only (manage_alm is false); its bindings are managed")
                else:
                    alms[a["key"]] = {"url": a.get("url", ""), "app_id": a.get("appId"), "client_id": a.get("clientId")}
                    self.report.note("Secrets to provide", f"TF_VAR_alm_secrets[\"{a['key']}\"] (client_secret, private_key, webhook_secret)")
        return alms

    def instance(self) -> Json:
        """The instance-wide variables: settings, secured setting keys, new code period."""
        inst = self.snap["instance.json"]
        managed = []
        for s in inst["settings"]:
            if s.get("inherited") or s["key"] in self.settings.skip_settings:
                continue
            if s["key"] in V2_ONLY_SETTINGS:
                self.report.note("Not managed", f"global setting {s['key']}: only settable through API v2 (the provider uses v1)")
            elif not re.match(r"^(sonar|provisioning)\.", s["key"]):
                self.report.note("Not managed", f"global setting {s['key']}: key outside sonar.* / provisioning.*")
            else:
                managed.append(s)
        kinds, unknown = split_settings(managed)
        for k in unknown:
            self.report.note("Not managed", f"global setting {k}: no value, values or fieldValues")
        data: Json = {"settings": kinds.pop("settings", {}), **kinds}
        for key in sorted(k for k in inst.get("secured_set", []) if k in self.settings.skip_settings):
            self.report.note("Not managed", f"secured setting {key}: in skip_settings, stays as it is in SonarQube")
        if secured := sorted(k for k in inst.get("secured_set", []) if k not in self.settings.skip_settings):
            data["secured_setting_keys"] = secured
        for key in secured:
            self.report.note("Secrets to provide", f"TF_VAR_secured_settings[\"{key}\"] - the API never returns the value")
        if ncp := inst.get("new_code_period"):
            data["new_code_period"] = {k: ncp[k] for k in ("type", "value") if ncp.get(k)}
        for p in sorted(inst.get("plugins", []), key=lambda p: p["key"]):
            self.report.note("Not managed", f"plugin {p['key']} - part of the server deployment")
        for w in inst.get("webhooks", []):
            self.report.note("Not managed", f"global {webhook(w)}")
        return data

    def conventions(self) -> Conventions:
        """The default project template: its name, its groups as the standard groups, its project-creator grant."""
        perms = self.snap["permissions.json"]
        tid = next((d["templateId"] for d in perms["defaults"] if d["qualifier"] == "TRK"), None)
        tpl = next((t for t in perms["templates"] if t["id"] == tid), None)
        if tpl is None:
            sys.exit(f"no default permission template for projects (TRK) in permissions.json (default id: {tid}) - set one in SonarQube and fetch again")
        standard = {}
        for g in tpl["groups"]:
            if g["name"] in self.settings.ignore_groups:
                self.report.note("Not managed", f"template '{tpl['name']}': group {g['name']} ({', '.join(g['permissions'])})")
            elif not set(g["permissions"]) & set(PROJECT_PERMISSIONS):
                self.report.note("Not managed", f"template '{tpl['name']}': group {g['name']} ({', '.join(g['permissions'])}) - the API never grants it")
            else:
                standard[g["name"]] = self.sets.name(g["permissions"])
                if dropped := sorted(set(g["permissions"]) - set(PROJECT_PERMISSIONS)):
                    self.report.note("Not managed", f"template '{tpl['name']}': group {g['name']} {', '.join(dropped)} - the API never grants it")
        for u in tpl["users"]:
            self.report.note("Not managed", f"template '{tpl['name']}': user {u['login']} ({', '.join(u['permissions'])}) - templates only grant to groups here")
        creator = {x["key"] for x in tpl.get("permissions", []) if x.get("withProjectCreator")}
        if creator:
            self.report.note("Not managed", f"template '{tpl['name']}': project creator gets {', '.join(sorted(creator))} - "
                      "these per-project creator grants are left as they are")
        if tpl.get("projectKeyPattern"):
            self.report.note("Not managed", f"template '{tpl['name']}': projectKeyPattern {tpl['projectKeyPattern']}")
        for t in perms["templates"]:
            if t["id"] != tid:
                self.report.note("Not managed", f"permission template '{t['name']}' (only the default one is modelled)")
                if t.get("projectKeyPattern"):
                    self.report.note("Check before the apply", f"template '{t['name']}' has projectKeyPattern {t['projectKeyPattern']}: it, not the default "
                           "template, applies to new projects whose key matches - the token's user may lose Browse on them (README: SONAR_TOKEN)")
        glob = perms.get("global", {})
        for g in glob.get("groups", []):
            self.report.note("Not managed", f"global permission: group {g['name']} ({', '.join(g['permissions'])})")
        for u in glob.get("users", []):
            self.report.note("Not managed", f"global permission: user {u['login']} ({', '.join(u['permissions'])})")
        return Conventions(tpl["name"], standard, creator)

    def views(self) -> None:
        for a in self.snap.get("applications.json", []):
            for br in a.get("branches", []):
                if not br.get("isMain"):
                    self.report.note("Not managed", f"application {a['key']}: branch {br['name']}")
            self.model.emit(f"data/applications/{a['key']}.yaml", {
                "name": a["name"], "description": a.get("description", ""), "visibility": a.get("visibility", "private"),
                "tags": a.get("tags", []), "projects": sorted(p["key"] for p in a.get("projects", []))})
        for v in self.snap.get("portfolios.json", []):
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
                    self.report.note("Not managed", f"portfolio {v['key']}: sub-portfolio {s.get('name') or s['key']}")
            self.model.emit(f"data/portfolios/{v['key']}.yaml", data)
