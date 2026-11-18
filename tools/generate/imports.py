"""Write `import` blocks for every planned create whose object already exists in SonarQube,
so the first apply adopts instead of duplicating. Offline (plan JSON + raw SonarQube data).

  uv run python -m tools.generate.imports
  uv run python -m tools.generate.imports --self-test

Each planned create is sorted into one of:
  import      exists in the raw data and the provider can import it -> imports.tf
  idempotent  exists, cannot be imported, but creating it only re-applies the same state
  new         not in the raw data: a genuinely new object (e.g. a project added to the data)
  conflict    exists, cannot be imported, and a create would fail -> exit code 1
Plan again afterwards: what is left are the real differences between data and server.
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

from tools.lib.sonar_ids import IDEMPOTENT_CREATE, NO_IMPORTER, import_id

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG = {
    "plan": "environments/main/plan.json",
    "snapshot": ".bootstrap/raw/sonarqube",
    "out_dir": "environments/main",
    "file_name": "imports.tf",
}


class Snapshot:
    """Lookups 'does this object exist, and what is its server-side ID'."""

    def __init__(self, snap: dict):
        self.projects = {p["key"]: p for p in snap["projects.json"]}
        self.gates = {g["name"] for g in snap["quality_gates.json"]}
        self.profiles = {(p["name"], p["language"]): p["key"] for p in snap["quality_profiles.json"]}
        self.templates = {t["name"]: t["id"] for t in snap["permissions.json"]["templates"]}
        self.rules = {r["key"] for r in snap["rules.json"]}
        inst = snap["instance.json"]
        self.settings = {s["key"] for s in inst["settings"] if not s.get("inherited")}
        self.secured = set(inst.get("secured_set", []))
        self.alm = {a["key"] for items in snap["alm.json"].values() for a in items}
        self.views = {v["key"] for v in snap.get("applications.json", []) + snap.get("portfolios.json", [])}

    def lookup(self, rtype: str, v: dict) -> tuple[bool, str | None]:
        """(exists, server_id)."""
        p = self.projects.get(v.get("project") or v.get("project_key") or v.get("projectkey") or "")
        match rtype:
            case "sonarqube_project":
                return v["project"] in self.projects, None
            case "sonarqube_qualitygate":
                return v["name"] in self.gates, None
            case "sonarqube_qualityprofile":
                key = self.profiles.get((v["name"], v["language"]))
                return key is not None, key
            case "sonarqube_permission_template":
                tid = self.templates.get(v["name"])
                return tid is not None, tid
            case "sonarqube_permission_template_default" | "sonarqube_plugin":
                return True, None
            case "sonarqube_rule":
                return import_id(rtype, v) in self.rules, None
            case "sonarqube_setting":
                return v["key"] in self.settings, None
            case "sonarqube_secured_setting":
                return v["key"] in self.secured, None
            case "sonarqube_new_code_periods":
                return (p is not None and not (p.get("new_code_period") or {}).get("inherited", True)) if v.get("project") else True, None
            case "sonarqube_qualitygate_project_association":
                return p is not None and p["quality_gate"]["name"] == v["gatename"] and not p["quality_gate"].get("default"), None
            case "sonarqube_qualityprofile_project_association":
                return p is not None and any(x["name"] == v["quality_profile"] and x["language"] == v["language"] for x in p["quality_profiles"]), None
            case "sonarqube_project_links":
                link = next((l for l in (p or {}).get("links", []) if l.get("name") == v["name"]), None)
                return link is not None, link and link["id"]
            case "sonarqube_project_main_branch":
                return p is not None and any(b["name"] == v["name"] for b in p["branches"]), None
            case "sonarqube_github_binding":
                return p is not None and p.get("binding") is not None, None
            case "sonarqube_alm_github":
                return v["key"] in self.alm, None
            case "sonarqube_application" | "sonarqube_portfolio":
                return v["key"] in self.views, None
            case "sonarqube_permissions" | "sonarqube_qualityprofile_activate_rule" | "sonarqube_qualityprofile_deactivate_rule" \
                    | "sonarqube_qualitygate_usergroup_association" | "sonarqube_qualityprofile_usergroup_association":
                return True, None  # re-applying is harmless whether or not it exists
        return False, None


def classify(plan: dict, snap: Snapshot, ours: set[str] = frozenset()) -> dict[str, list]:
    """ours: addresses already in our generated file (other import blocks are left alone)."""
    out = {"import": [], "idempotent": [], "new": [], "conflict": []}
    for rc in plan.get("resource_changes", []):
        if rc.get("mode") != "managed":
            continue
        if imp := rc["change"].get("importing"):
            if rc["address"] in ours:  # written by an earlier run: keep it
                out["import"].append((rc["address"], imp["id"]))
            continue
        if rc["change"]["actions"] != ["create"]:
            continue
        rtype, after = rc["type"], rc["change"].get("after") or {}
        exists, server_id = snap.lookup(rtype, after)
        iid = import_id(rtype, after, server_id) if exists else None
        if not exists:
            out["new"].append(rc["address"])
        elif iid and rtype not in NO_IMPORTER:
            out["import"].append((rc["address"], iid))
        elif rtype in IDEMPOTENT_CREATE:
            out["idempotent"].append(rc["address"])
        else:
            out["conflict"].append(rc["address"])
    return out


def render(imports: list[tuple[str, str]]) -> str:
    header = "# GENERATED by tools/generate/imports.py - apply once, then delete this file.\n"
    return header + "".join(f"\nimport {{\n  to = {to}\n  id = {json.dumps(iid)}\n}}\n" for to, iid in imports)


def self_test() -> None:
    snap = Snapshot({
        "projects.json": [{"key": "A:x", "quality_gate": {"name": "G", "default": False}, "quality_profiles": [],
                           "links": [{"id": "L1", "name": "Docs"}], "branches": [{"name": "main"}], "binding": None}],
        "quality_gates.json": [{"name": "G"}], "quality_profiles.json": [{"name": "P", "language": "java", "key": "PK"}],
        "permissions.json": {"templates": [{"name": "T", "id": "T1"}]}, "rules.json": [],
        "instance.json": {"settings": [], "secured_set": []}, "alm.json": {"github": [{"key": "gh"}]},
    })
    rc = lambda a, t, after: {"mode": "managed", "address": a, "type": t, "change": {"actions": ["create"], "after": after}}  # noqa: E731
    r = classify({"resource_changes": [
        rc("p.x", "sonarqube_project", {"project": "A:x"}),
        rc("p.new", "sonarqube_project", {"project": "A:new"}),
        rc("l.x", "sonarqube_project_links", {"project_key": "A:x", "name": "Docs"}),
        rc("q.x", "sonarqube_qualityprofile", {"name": "P", "language": "java"}),
        rc("perm", "sonarqube_permissions", {"group_name": "g", "project_key": "A:x"}),
        rc("alm", "sonarqube_alm_github", {"key": "gh"}),
    ]}, snap)
    assert r["import"] == [("p.x", "A:x?retrieve_badge_token=false"), ("l.x", "L1/A:x"), ("q.x", "PK")], r
    assert r["new"] == ["p.new"] and r["idempotent"] == ["perm"] and r["conflict"] == ["alm"], r
    assert 'to = p.x\n  id = "A:x?retrieve_badge_token=false"' in render(r["import"])
    print("self-test ok")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--plan", default=CONFIG["plan"], help="plan JSON (default: %(default)s)")
    p.add_argument("--snapshot", default=CONFIG["snapshot"], help="raw SonarQube data (default: %(default)s)")
    p.add_argument("--out-dir", default=CONFIG["out_dir"], help="root module directory (default: %(default)s)")
    p.add_argument("--self-test", action="store_true", help="run built-in checks and exit")
    args = p.parse_args()
    if args.self_test:
        return self_test()

    snap = Snapshot({f.name: json.loads(f.read_text()) for f in Path(args.snapshot).glob("*.json")})
    path = Path(args.out_dir) / CONFIG["file_name"]
    ours = set(re.findall(r"^  to = (.+)$", path.read_text(), re.MULTILINE)) if path.exists() else set()
    result = classify(json.loads(Path(args.plan).read_text()), snap, ours)
    if result["import"]:
        path.write_text(render(result["import"]))
        print(f"wrote {path}")
    print(", ".join(f"{len(v)} {k}" for k, v in result.items()))
    for kind in ("new", "conflict"):
        types = Counter(a.rsplit(".", 2)[-2].split("[")[0] if "." in a else a for a in result[kind])
        if types:
            print(f"  {kind}: " + ", ".join(f"{n} {t}" for t, n in types.most_common()))
    if result["conflict"]:
        print("\nCONFLICT - exist in SonarQube but cannot be imported; the apply would fail on these:", file=sys.stderr)
        for a in result["conflict"]:
            print(f"  {a}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
