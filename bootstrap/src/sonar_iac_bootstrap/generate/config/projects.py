"""The project mapper: one SonarQube project into the data of its project file (modules/project)."""

import re

from sonar_iac.common import Json
from sonar_iac.projects import BUILT_IN_LINK_TYPES
from sonar_iac_bootstrap.generate.config.model import Report, webhook
from sonar_iac_bootstrap.generate.config.permissions import IMPLICIT_PUBLIC, PROJECT_UNLISTED, PermissionSets
from sonar_iac_bootstrap.generate.config.platform import Conventions
from sonar_iac_bootstrap.lib.snapshot import Snapshot, main_branch, project_period, split_settings
from sonar_iac_bootstrap.settings import Settings

PROPERTY_TAG_PREFIXES = {"sof_code": "sof-", "service_id": "service-"}


class ProjectMapper:
    def __init__(self, snap: Snapshot, settings: Settings, properties: Json, report: Report, sets: PermissionSets) -> None:
        self.snap, self.settings, self.properties, self.report, self.sets = snap, settings, properties, report, sets

    def map(self, p: Json, gates: dict[str, str], profiles: dict[tuple[str, str], str], conv: Conventions) -> Json:
        """One entry of projects.json as the data of its project file; what the file cannot hold goes to the report."""
        standard = conv.standard
        key = p["key"]
        props = self.properties.get(key, {})
        d = {"key": key, "name": p["name"], **{f: props[f] for f in PROPERTY_TAG_PREFIXES if f in props}}
        public = p.get("visibility") == "public"
        if public:
            d["visibility"] = "public"
        derived = {re.sub(r"[^a-z0-9._+#-]", "-", f"{prefix}{d[f]}".lower()) for f, prefix in PROPERTY_TAG_PREFIXES.items() if f in d}
        if tags := sorted(set(p.get("tags", [])) - set(self.settings.standard_tags) - derived):
            d["tags"] = tags
        gate = p["quality_gate"]
        if not gate.get("default"):
            if "/" in gate["name"]:
                self.report.needs_rename.setdefault(("quality_gate", gate["name"], ""), []).append(key)
                self.report.note("Left as is", f"{key}: gate '{gate['name']}' contains '/' - rename it (reports/needs_rename.csv)")
            elif gate["name"] in gates:
                d["quality_gate"] = gates[gate["name"]]
            else:
                self.report.note("Left as is", f"{key}: built-in gate '{gate['name']}' (assignment not managed)")
        for prof in p["quality_profiles"]:
            if prof["isDefault"]:
                continue
            if "/" in prof["name"]:
                self.report.needs_rename.setdefault(("quality_profile", prof["name"], prof["language"]), []).append(key)
                self.report.note("Left as is", f"{key}: profile '{prof['name']}' ({prof['language']}) contains '/' - rename it (reports/needs_rename.csv)")
            elif (prof["language"], prof["name"]) in profiles:
                d.setdefault("quality_profiles", {})[prof["language"]] = profiles[(prof["language"], prof["name"])]
            else:
                self.report.note("Left as is", f"{key}: built-in profile '{prof['name']}' ({prof['language']}) (assignment not managed)")

        implicit = IMPLICIT_PUBLIC if public else set()
        # architectureadmin is listed, never granted: a grant of only that is no grant
        groups = {g["name"]: (set(g["permissions"]) - PROJECT_UNLISTED) | implicit for g in p["groups"]
                  if g["name"] not in self.settings.ignore_groups and (set(g["permissions"]) - PROJECT_UNLISTED) | implicit}
        follow = self.settings.follow_standard_permissions
        differs = {g: perms for g, perms in groups.items()
                   if g in standard and perms != (set(self.sets.sets[standard[g]]) - PROJECT_UNLISTED) | implicit}
        missing = sorted(g for g in standard if g not in groups)
        if follow:
            for g, perms in sorted(differs.items()):
                self.report.note("Permissions set to the standard", f"{key}: {g}: {', '.join(sorted(perms))} -> {standard[g]}")
            for g in missing:
                self.report.note("Permissions set to the standard", f"{key}: {g}: (none) -> {standard[g]}")
        elif differs or missing:
            self.report.note("Permissions differ from the standard (kept)",
                      f"{key}: " + "; ".join([f"{g}: {', '.join(sorted(perms))}" for g, perms in sorted(differs.items())] + [f"{g}: (none)" for g in missing]))
        if roles := {g: self.sets.name(perms) for g, perms in sorted(groups.items()) if g not in standard or (g in differs and not follow)}:
            d["group_roles"] = roles
        if missing and not follow:
            d["exclude_standard_groups"] = missing
        users = {}
        for u in p["users"]:
            perms = (set(u["permissions"]) - PROJECT_UNLISTED) | implicit
            if not perms:
                continue
            if conv.creator and perms == (conv.creator - PROJECT_UNLISTED) | implicit:
                self.report.note("Left as is", f"{key}: user {u['login']} - the template's project-creator grant (not managed)")
            elif u["login"] != u["login"].lower():
                self.report.note("Not managed", f"{key}: user {u['login']} ({', '.join(sorted(perms))}) - upper-case login, the provider cannot read it back")
            else:
                users[u["login"]] = self.sets.name(perms)
        if users:
            d["user_roles"] = dict(sorted(users.items()))

        managed = [s for s in p["settings"] if s["key"].startswith("sonar.") and not s["key"].endswith(".secured")]
        for s in p["settings"]:
            if s not in managed:
                self.report.note("Not managed", f"{key}: setting {s['key']} (secured or outside sonar.*)")
        kinds, unknown = split_settings(managed)
        for k in unknown:
            self.report.note("Not managed", f"{key}: setting {k} (no value, values or fieldValues)")
        d.update(kinds)
        links = {}
        for link in p["links"]:
            if link.get("name", "").lower() in BUILT_IN_LINK_TYPES:
                self.report.note("Not managed", f"{key}: link {link['name']} (built-in type, set by the scanner: sonar.links.*)")
            elif not link.get("name") or link["name"] in links:
                self.report.note("Not managed", f"{key}: link {link.get('name') or link.get('type')} (unnamed or duplicate name)")
            else:
                links[link["name"]] = link["url"]
        if links:
            d["links"] = links
        main = main_branch(p)
        if main != "main":
            d["main_branch"] = main
        if ncp := project_period(p):
            d["new_code_period"] = {k: ncp[k] for k in ("type", "value") if ncp.get(k)}
        for x in p.get("branch_new_code_periods", []):
            if x.get("branchKey") and x is not ncp:
                self.report.note("Not managed", f"{key}: branch {x['branchKey']} new code period {x['type']} {x.get('value', '')}".rstrip())
        for w in p.get("webhooks", []):
            self.report.note("Not managed", f"{key}: {webhook(w)}")
        if b := p.get("binding"):
            if b.get("alm") != "github":
                self.report.note("Left as is", f"{key}: {b.get('alm')} binding to {b.get('key')} (only GitHub is supported)")
            else:
                d["binding"] = {"alm": b["key"], "repository": b.get("repository", "")}
                if b.get("monorepo") is not None:
                    d["binding"]["monorepo"] = b["monorepo"]
                if b.get("summaryCommentEnabled") is not None:
                    d["binding"]["summary_comment_enabled"] = b["summaryCommentEnabled"]
        elif self.settings.add_matched_bindings and (repo := self.properties.get(key, {}).get("suggested_binding")):
            alm = self.settings.matched_binding_alm or self.only_github_alm()
            if not alm:
                self.report.note("Bindings not added", f"{key}: {repo} - set matched_binding_alm (no single GitHub integration)")
            else:
                d["binding"] = {"alm": alm, "repository": repo}
                self.report.note("Bindings added from the match", f"{key}: {repo} (new - the plan creates it)")
        return d

    def only_github_alm(self) -> str | None:
        keys = [a["key"] for a in self.snap["alm.json"].get("github", [])]
        return keys[0] if len(keys) == 1 else None
