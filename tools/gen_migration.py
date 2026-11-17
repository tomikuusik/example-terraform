"""Generate `moved` / `import` blocks that turn a legacy state into the new layout
without destroying anything.

Inputs:
  --legacy-state  `tofu show -json` of the legacy state (what exists today)
  --plan          `tofu show -json plan.tfplan` of the NEW code run against that state
Every legacy instance the plan wants to delete is matched to an instance the plan wants
to create, by type + identity (project key; principal + scope for permissions; name for
groups/gates/templates; ...). Then:
  * same type, no force-new attribute differs  -> `moved`   (migration_moved.tf)
  * a force-new attribute differs (e.g. template_id -> template_name), which a move
    would turn into a replace                   -> `import` + `removed { destroy = false }`
                                                   (migration_imports.tf)
  * no partner found                            -> reported, nothing generated
The files go into the root module directory (OpenTofu ignores sub-folders).
"""

import argparse
import json
import sys
from pathlib import Path

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG = {
    "legacy_state": "legacy/state.json",
    "plan": "environments/demo/plan.json",
    "out_dir": "environments/demo",
}
# Attributes the provider marks ForceNew (checked in the v0.16.30 source). If one differs,
# `moved` would plan a replace, so we import instead.
FORCE_NEW = {
    "sonarqube_group": ["name"],
    "sonarqube_group_member": ["name", "login_name"],
    "sonarqube_user": ["login_name", "name"],
    "sonarqube_permission_template": ["name"],
    "sonarqube_permissions": ["group_name", "login_name", "special_group_name", "project_key", "template_id", "template_name"],
    "sonarqube_project": ["name"],
    "sonarqube_qualitygate": [],
    "sonarqube_qualityprofile": ["name", "language", "is_default", "parent"],
    "sonarqube_qualitygate_project_association": ["gatename", "projectkey"],
    "sonarqube_qualityprofile_project_association": ["quality_profile", "project", "language"],
    "sonarqube_webhook": ["project"],
    "sonarqube_setting": [],
}


def identity(rtype: str, v: dict, template_names: dict[str, str]):
    """What makes two instances 'the same thing in SonarQube'. None = type not supported."""
    match rtype:
        case "sonarqube_project":
            return v.get("project")
        case "sonarqube_permissions":
            principal = v.get("group_name") or v.get("login_name") or v.get("special_group_name")
            if v.get("project_key"):
                scope = "project:" + v["project_key"]
            elif v.get("template_name") or v.get("template_id"):
                scope = "template:" + (v.get("template_name") or template_names.get(v["template_id"], v["template_id"]))
            else:
                scope = "global"
            return (principal, scope)
        case "sonarqube_group" | "sonarqube_permission_template" | "sonarqube_qualitygate":
            return v.get("name")
        case "sonarqube_group_member":
            return (v.get("name"), v.get("login_name"))
        case "sonarqube_user":
            return v.get("login_name")
        case "sonarqube_qualityprofile":
            return (v.get("name"), v.get("language"))
        case "sonarqube_qualitygate_project_association":
            return v.get("projectkey")
        case "sonarqube_qualityprofile_project_association":
            return (v.get("project"), v.get("language"))
        case "sonarqube_webhook":
            return (v.get("name"), v.get("project"))
        case "sonarqube_setting":
            return v.get("key")
    return None


def import_id(rtype: str, new: dict, old: dict) -> str | None:
    """Import ID formats, from the provider's importer functions. None = not importable."""
    match rtype:
        case "sonarqube_permissions":
            principal = new.get("group_name") or new.get("login_name") or new.get("special_group_name")
            if new.get("project_key"):
                scope = "p_" + new["project_key"]
            elif new.get("template_name"):
                scope = "tn_" + new["template_name"]
            elif new.get("template_id"):
                scope = "t_" + new["template_id"]
            else:
                scope = ""
            full = f"{principal}:{scope}" if scope else principal
            # The importer splits on ':' - keys like PAY:checkout cannot be expressed.
            return None if full.count(":") > 1 else full
        case "sonarqube_project":
            return f"{new['project']}?retrieve_badge_token=false"
        case "sonarqube_group" | "sonarqube_qualitygate":
            return new["name"]
        case "sonarqube_qualitygate_project_association":
            return f"{new['gatename']}/{new['projectkey']}"
        case "sonarqube_qualityprofile_project_association":
            return f"{new['quality_profile']}/{new['project']}/{new['language']}"
        case "sonarqube_setting":
            return new["key"]
        case "sonarqube_permission_template" | "sonarqube_qualityprofile" | "sonarqube_webhook":
            return old.get("id")  # server-side ID, unchanged by the migration
    return None


def state_instances(module: dict) -> list[dict]:
    out = [r for r in module.get("resources", []) if r.get("mode") == "managed"]
    for child in module.get("child_modules", []):
        out += state_instances(child)
    return out


def resource_address(instance_address: str) -> str:
    """sonarqube_x.y["k"] -> sonarqube_x.y (removed blocks take resource addresses)."""
    return instance_address.split("[", 1)[0]


def hcl(s: str) -> str:
    return json.dumps(s)  # JSON string escaping is valid HCL


def plan_migration(legacy: dict, plan: dict) -> dict:
    old = {r["address"]: r for r in state_instances(legacy.get("values", {}).get("root_module", {}))}
    template_names = {r["values"]["id"]: r["values"]["name"] for r in old.values() if r["type"] == "sonarqube_permission_template"}

    deletes, creates = [], {}
    for rc in plan.get("resource_changes", []):
        actions = rc["change"]["actions"]
        if rc.get("mode") != "managed":
            continue
        if actions == ["delete"] and rc["address"] in old:
            deletes.append(rc["address"])
        elif actions == ["create"]:
            after = rc["change"].get("after") or {}
            key = (rc["type"], identity(rc["type"], after, template_names))
            creates.setdefault(key, []).append((rc["address"], after, rc["change"].get("after_unknown") or {}))

    result = {"moved": [], "imports": [], "removed": set(), "unmatched": []}
    for addr in deletes:
        o = old[addr]
        ident = identity(o["type"], o["values"], template_names)
        candidates = creates.get((o["type"], ident), []) if ident is not None else []
        if len(candidates) != 1:
            why = "no matching new resource" if not candidates else f"{len(candidates)} possible targets"
            result["unmatched"].append(f"{addr}  ({why}; identity={ident})")
            continue
        new_addr, after, unknown = candidates[0]
        changed = [
            a for a in FORCE_NEW.get(o["type"], [])
            if not unknown.get(a) and (after.get(a) or None) != (o["values"].get(a) or None)
        ]
        if not changed:
            result["moved"].append((addr, new_addr))
            continue
        iid = import_id(o["type"], after, o["values"])
        if iid is None:
            result["unmatched"].append(f"{addr} -> {new_addr}  (force-new change in {changed}, and not importable)")
            continue
        result["imports"].append((new_addr, iid, addr, changed))
        result["removed"].add(resource_address(addr))
    return result


def write_files(result: dict, out_dir: Path) -> None:
    header = "# GENERATED by tools/gen_migration.py - review, apply, then delete this file.\n"
    files = {
        "migration_moved.tf": "".join(f"\nmoved {{\n  from = {a}\n  to   = {b}\n}}\n" for a, b in result["moved"]),
        "migration_imports.tf": "".join(
            f"\n# was {old} - force-new change in {', '.join(changed)}, so import instead of move\n"
            f"import {{\n  to = {new}\n  id = {hcl(iid)}\n}}\n"
            for new, iid, old, changed in result["imports"]
        ) + "".join(
            f"\n# forget the legacy address without deleting the object (it is imported above)\n"
            f"removed {{\n  from = {r}\n  lifecycle {{\n    destroy = false\n  }}\n}}\n"
            for r in sorted(result["removed"])
        ),
    }
    for name, body in files.items():
        path = out_dir / name
        if body:
            path.write_text(header + body)
            print(f"wrote {path}")
        elif path.exists():
            path.unlink()
            print(f"removed stale {path}")


def self_test() -> None:
    legacy = {"values": {"root_module": {"resources": [
        {"mode": "managed", "type": "sonarqube_project", "address": 'sonarqube_project.p["A:x"]', "values": {"project": "A:x", "name": "X"}},
        {"mode": "managed", "type": "sonarqube_permission_template", "address": "sonarqube_permission_template.t", "values": {"id": "T1", "name": "Tpl"}},
        {"mode": "managed", "type": "sonarqube_permissions", "address": 'sonarqube_permissions.g["G"]', "values": {"group_name": "G", "template_id": "T1"}},
        {"mode": "managed", "type": "sonarqube_project", "address": 'sonarqube_project.p["A:gone"]', "values": {"project": "A:gone", "name": "Gone"}},
    ]}}}
    rc = lambda a, t, acts, after=None: {"mode": "managed", "address": a, "type": t, "change": {"actions": acts, "after": after, "after_unknown": {}}}  # noqa: E731
    plan = {"resource_changes": [
        rc('sonarqube_project.p["A:x"]', "sonarqube_project", ["delete"]),
        rc('sonarqube_project.p["A:gone"]', "sonarqube_project", ["delete"]),
        rc('sonarqube_permissions.g["G"]', "sonarqube_permissions", ["delete"]),
        rc('module.f.sonarqube_project.this', "sonarqube_project", ["create"], {"project": "A:x", "name": "X"}),
        rc('module.p.sonarqube_permissions.t["G"]', "sonarqube_permissions", ["create"], {"group_name": "G", "template_name": "Tpl"}),
    ]}
    r = plan_migration(legacy, plan)
    assert r["moved"] == [('sonarqube_project.p["A:x"]', "module.f.sonarqube_project.this")], r
    assert r["imports"][0][:2] == ('module.p.sonarqube_permissions.t["G"]', "G:tn_Tpl"), r
    assert r["removed"] == {"sonarqube_permissions.g"}, r
    assert len(r["unmatched"]) == 1 and "A:gone" in r["unmatched"][0], r
    print("self-test ok")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--legacy-state", default=CONFIG["legacy_state"], help="default: %(default)s")
    p.add_argument("--plan", default=CONFIG["plan"], help="default: %(default)s")
    p.add_argument("--out-dir", default=CONFIG["out_dir"], help="root module directory (default: %(default)s)")
    p.add_argument("--self-test", action="store_true", help="run built-in checks and exit")
    args = p.parse_args()
    if args.self_test:
        return self_test()

    result = plan_migration(json.loads(Path(args.legacy_state).read_text()), json.loads(Path(args.plan).read_text()))
    print(f"{len(result['moved'])} moved, {len(result['imports'])} imported, "
          f"{len(result['removed'])} legacy resources forgotten, {len(result['unmatched'])} unmatched")
    write_files(result, Path(args.out_dir))
    if result["unmatched"]:
        print("\nUNMATCHED - these would still be destroyed; handle them by hand:", file=sys.stderr)
        for line in result["unmatched"]:
            print(f"  {line}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
