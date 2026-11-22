"""Project files and their folders (modules/project-factory, modules/project)."""

import re
from datetime import datetime

from bootstrap.generate.config.context import (
    CLEANUP,
    CONFLICT,
    IMPLICIT_PUBLIC,
    PROJECT_UNLISTED,
    PROPERTY_TAG_PREFIXES,
    UNOWNED,
    Converter,
    clean_folder,
    webhook,
)
from bootstrap.lib.snapshot import main_branch, project_period, split_settings
from tools.lib.common import Json
from tools.schemas import BUILT_IN_LINK_TYPES


def folder(c: Converter, p: Json) -> str:
    name, reason = placement(c, p)
    if reason:
        c.note(f"Folder {name}", f"{p['key']}: {reason}")
    return name


def placement(c: Converter, p: Json) -> tuple[str, str]:
    """(folder, why; "" for a service folder): _cleanup, _conflict, _unowned, s<service_id> - first wins
    (a stale project is a cleanup candidate even if owned)."""
    last = p.get("lastAnalysisDate")
    if last is None:
        return CLEANUP, "never analyzed"
    age = (c.now - datetime.strptime(last, "%Y-%m-%dT%H:%M:%S%z")).days
    if age > c.cfg["cleanup_after_days"]:
        return CLEANUP, f"last analysis {last[:10]} ({age} days before the fetch)"
    props = c.properties.get(p["key"])
    if props and props.get("conflict"):
        return CONFLICT, props["conflict"]
    if props is None:
        return UNOWNED, "no matching GitHub repository (reports/match.md)"
    if not props.get("service_id"):
        return UNOWNED, "GitHub repository has no service_id"
    return clean_folder("s" + props["service_id"]), ""


def project(c: Converter, p: Json, gates: dict[str, str], profiles: dict[tuple[str, str], str], standard: dict[str, str]) -> Json:
    key = p["key"]
    props = c.properties.get(key, {})
    d = {"key": key, "name": p["name"], **{f: props[f] for f in PROPERTY_TAG_PREFIXES if f in props}}
    public = p.get("visibility") == "public"
    if public:
        d["visibility"] = "public"
    # Tags the factory derives from sof_code / service_id are not repeated in `tags`.
    derived = {re.sub(r"[^a-z0-9._+#-]", "-", f"{prefix}{d[f]}".lower()) for f, prefix in PROPERTY_TAG_PREFIXES.items() if f in d}
    if tags := sorted(set(p.get("tags", [])) - set(c.cfg["standard_tags"]) - derived):
        d["tags"] = tags
    gate = p["quality_gate"]
    if not gate.get("default"):
        if "/" in gate["name"]:
            c.needs_rename.setdefault(("quality_gate", gate["name"], ""), []).append(key)
            c.note("Left as is", f"{key}: gate '{gate['name']}' contains '/' - rename it (reports/needs_rename.csv)")
        elif gate["name"] in gates:
            d["quality_gate"] = gates[gate["name"]]
        else:
            c.note("Left as is", f"{key}: built-in gate '{gate['name']}' (assignment not managed)")
    for prof in p["quality_profiles"]:
        if prof["isDefault"]:
            continue
        if "/" in prof["name"]:
            c.needs_rename.setdefault(("quality_profile", prof["name"], prof["language"]), []).append(key)
            c.note("Left as is", f"{key}: profile '{prof['name']}' ({prof['language']}) contains '/' - rename it (reports/needs_rename.csv)")
        elif (prof["language"], prof["name"]) in profiles:
            d.setdefault("quality_profiles", {})[prof["language"]] = profiles[(prof["language"], prof["name"])]
        else:
            c.note("Left as is", f"{key}: built-in profile '{prof['name']}' ({prof['language']}) (assignment not managed)")

    implicit = IMPLICIT_PUBLIC if public else set()
    groups = {g["name"]: set(g["permissions"]) | implicit for g in p["groups"] if g["name"] not in c.cfg["ignore_groups"]}
    # A standard group with its standard permissions comes from data_merges - not written.
    follow = c.cfg["follow_standard_permissions"]
    # architectureadmin is never listed on a project (the module does not grant it there either)
    differs = {g: perms for g, perms in groups.items()
               if g in standard and perms != (set(c.perm_sets[standard[g]]) - PROJECT_UNLISTED) | implicit}
    missing = sorted(g for g in standard if g not in groups)
    if follow:
        for g, perms in sorted(differs.items()):
            c.note("Permissions set to the standard", f"{key}: {g}: {', '.join(sorted(perms))} -> {standard[g]}")
        for g in missing:
            c.note("Permissions set to the standard", f"{key}: {g}: (none) -> {standard[g]}")
    elif differs or missing:
        c.note("Permissions differ from the standard (kept)",
                  f"{key}: " + "; ".join([f"{g}: {', '.join(sorted(perms))}" for g, perms in sorted(differs.items())] + [f"{g}: (none)" for g in missing]))
    if roles := {g: c.set_name(perms) for g, perms in sorted(groups.items()) if g not in standard or (g in differs and not follow)}:
        d["group_roles"] = roles
    if missing and not follow:
        d["exclude_standard_groups"] = missing
    users = {}
    for u in p["users"]:
        perms = set(u["permissions"]) | implicit
        if c.creator_perms and perms == c.creator_perms | implicit:
            c.note("Left as is", f"{key}: user {u['login']} - the template's project-creator grant (not managed)")
        elif u["login"] != u["login"].lower():
            c.note("Not managed", f"{key}: user {u['login']} ({', '.join(sorted(perms))}) - upper-case login, the provider cannot read it back")
        else:
            users[u["login"]] = c.set_name(perms)
    if users:
        d["user_roles"] = dict(sorted(users.items()))

    managed = [s for s in p["settings"] if s["key"].startswith("sonar.") and not s["key"].endswith(".secured")]
    for s in p["settings"]:
        if s not in managed:
            c.note("Not managed", f"{key}: setting {s['key']} (secured or outside sonar.*)")
    kinds, unknown = split_settings(managed)
    for k in unknown:
        c.note("Not managed", f"{key}: setting {k} (no value, values or fieldValues)")
    d.update(kinds)
    links = {}
    for link in p["links"]:
        if link.get("name", "").lower() in BUILT_IN_LINK_TYPES:
            c.note("Not managed", f"{key}: link {link['name']} (built-in type, set by the scanner: sonar.links.*)")
        elif not link.get("name") or link["name"] in links:
            c.note("Not managed", f"{key}: link {link.get('name') or link.get('type')} (unnamed or duplicate name)")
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
            c.note("Not managed", f"{key}: branch {x['branchKey']} new code period {x['type']} {x.get('value', '')}".rstrip())
    for w in p.get("webhooks", []):
        c.note("Not managed", f"{key}: {webhook(w)}")
    if b := p.get("binding"):
        if b.get("alm") != "github":
            c.note("Left as is", f"{key}: {b.get('alm')} binding to {b.get('key')} (only GitHub is supported)")
        elif c.cfg["manage_alm"]:
            d["binding"] = {"alm": b["key"], "repository": b.get("repository", "")}
            if b.get("monorepo") is not None:
                d["binding"]["monorepo"] = b["monorepo"]
            if b.get("summaryCommentEnabled") is not None:
                d["binding"]["summary_comment_enabled"] = b["summaryCommentEnabled"]
        else:
            c.note("Left as is", f"{key}: GitHub binding to {b.get('key')} (manage_alm is false)")
    elif c.cfg["add_matched_bindings"] and (repo := c.properties.get(key, {}).get("suggested_binding")):
        alm = c.cfg["matched_binding_alm"] or only_github_alm(c)
        if not c.cfg["manage_alm"]:
            c.note("Bindings not added", f"{key}: {repo} - add_matched_bindings needs manage_alm: true")
        elif not alm:
            c.note("Bindings not added", f"{key}: {repo} - set matched_binding_alm (no single GitHub integration)")
        else:
            d["binding"] = {"alm": alm, "repository": repo}
            c.note("Bindings added from the match", f"{key}: {repo} (new - the plan creates it)")
    return d


def only_github_alm(c: Converter) -> str | None:
    keys = [a["key"] for a in c.snap["alm.json"].get("github", [])]
    return keys[0] if len(keys) == 1 else None


def team_defaults(c: Converter, projects: list[Json]) -> Json:
    """Values every project of the folder shares; removed from the projects."""
    team = {}
    for k in ("visibility", "quality_gate", "main_branch", "new_code_period"):
        vals = [p.get(k) for p in projects]
        if vals[0] is not None and all(v == vals[0] for v in vals):
            team[k] = vals[0]
    for k in ("quality_profiles", "group_roles", "user_roles", "settings", "multi_settings", "field_settings"):
        common = list(projects[0].get(k, {}).items())  # (key, value) pairs, order kept
        for p in projects[1:]:
            common = [i for i in common if i in p.get(k, {}).items()]
        if common:
            team[k] = dict(common)
    for k in ("tags", "exclude_standard_groups"):
        shared = set(projects[0].get(k, []))
        for p in projects[1:]:
            shared &= set(p.get(k, []))
        if shared:
            team[k] = sorted(shared)
    for p in projects:
        for k, v in team.items():
            if isinstance(v, dict):
                p[k] = {x: y for x, y in p[k].items() if x not in v}
            elif isinstance(v, list):
                p[k] = [x for x in p[k] if x not in v]
            else:
                p.pop(k)
            if p.get(k) in ({}, []):
                p.pop(k)
    return team
