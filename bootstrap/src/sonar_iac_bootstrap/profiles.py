"""The quality profiles with their rules, each relative to its parent."""

from sonar_iac_bootstrap.sonar import Json, Sonar
from sonar_iac_bootstrap.write import Output

SEARCH_WINDOW = 10_000


def activation(api: Sonar, rule: Json, listed: Json, profile: Json) -> Json:
    """The rule's activation in the profile: from rules/search, else from rules/show; stops if neither has it."""
    found = next((a for a in listed.get(rule["key"], []) if a.get("qProfile") == profile["key"]), None)
    if found is None:
        shown = api.get("rules/show", key=rule["key"], actives="true").get("actives", [])
        found = next((a for a in shown if a.get("qProfile") == profile["key"]), None)
    if found is None:
        raise SystemExit(f"quality profile {profile['name']!r} ({profile['language']}): rule {rule['key']} is active in rules/search "
                         "but has no activation for the profile in rules/search or rules/show; refusing to drop it")
    return found


def active_rules(api: Sonar, profile: Json) -> Json:
    """Rule key => severity, params, inherit and the rule's defaults, for one profile."""
    rules: Json = {}
    page = 1
    while True:
        data = api.get("rules/search", qprofile=profile["key"], activation="true", f="actives,severity,params", p=page, ps=500)
        total = data.get("paging", {}).get("total", data.get("total", 0))
        if total > SEARCH_WINDOW:
            raise SystemExit(f"quality profile {profile['name']!r} ({profile['language']}) has {total} active rules: rules/search returns {SEARCH_WINDOW} at most")
        for rule in data["rules"]:
            found = activation(api, rule, data.get("actives") or {}, profile)
            rules[rule["key"]] = {
                "severity": found.get("severity"),
                "params": {p["key"]: p["value"] for p in found.get("params", [])},
                "inherit": found.get("inherit", "NONE"),
                "prioritized": found.get("prioritizedRule", False),
                "default_severity": rule.get("severity"),
                "default_params": {p["key"]: p.get("defaultValue") for p in rule.get("params", [])},
            }
        if not data["rules"] or page * 500 >= total:
            return rules
        page += 1


def rule_changes(own: Json, parent: Json) -> Json:
    """What a profile activates or overrides, and the rules of its parent that it lacks. A severity or a param is
    written only where it differs from what the profile gets without it: the parent's value when the parent has
    the rule, else the rule's default. SonarQube activates a rule without a severity at the parent's severity."""
    activate: Json = {}
    for rule, active in sorted(own.items()):
        if active["inherit"] == "INHERITED":
            continue
        inherited = parent.get(rule, {})
        entry: Json = {}
        if active["severity"] != inherited.get("severity", active["default_severity"]):
            entry["severity"] = active["severity"]
        given = inherited.get("params", active["default_params"])
        if params := {name: value for name, value in active["params"].items() if value != given.get(name)}:
            entry["params"] = params
        activate[rule] = entry
    changes: Json = {}
    if activate:
        changes["activate"] = activate
    if deactivate := sorted(set(parent) - set(own)):
        changes["deactivate"] = deactivate
    return changes


def find_quality_profiles(api: Sonar) -> Json:
    """<language>/<name> => profile, with its parent as the instance lists it."""
    listed = {p["key"]: p for p in api.get("qualityprofiles/search")["profiles"]}
    return {f"{p['language']}/{p['name']}": p | {"parent": listed.get(p.get("parentKey", ""))} for p in listed.values() if not p["isBuiltIn"]}


def quality_profiles(api: Sonar, out: Output, found: Json) -> Json:
    """Language => name => profile. The rules of every parent are read too, built in or not: what a child deactivates
    shows only against its parent."""
    needed = {p["key"]: p for profile in found.values() for p in (profile, profile["parent"]) if p}
    rules = {key: active_rules(api, p) for key, p in needed.items()}
    result: Json = {}
    for name, p in found.items():
        parent = p["parent"]
        if parent and not parent["isBuiltIn"] and f"{parent['language']}/{parent['name']}" not in found:
            out.note("quality profile whose parent must be in the data too", f"{name}: {parent['language']}/{parent['name']}")
        for rule, active in rules[p["key"]].items():
            if active["prioritized"] and active["inherit"] != "INHERITED":
                out.note("rule whose priority the first apply removes", f"{name}: {rule}")
        entry: Json = {"is_default": bool(p["isDefault"])}
        if p.get("parentName"):
            entry["built_in_parent" if parent and parent["isBuiltIn"] else "parent"] = p["parentName"]
        who = {"qualityProfile": p["name"], "language": p["language"], "selected": "selected"}
        names = {"groups": sorted(g["name"] for g in api.pages("qualityprofiles/search_groups", "groups", ps=100, **who)),
                 "users": sorted(u["login"] for u in api.pages("qualityprofiles/search_users", "users", ps=100, **who))}
        if editors := {kind: found for kind, found in names.items() if found}:
            entry["editors"] = editors
        entry |= rule_changes(rules[p["key"]], rules.get(p.get("parentKey"), {}))
        result.setdefault(p["language"], {})[p["name"]] = entry
    return result
