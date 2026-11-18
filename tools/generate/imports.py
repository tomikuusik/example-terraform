"""Write `import` blocks for every object the data files describe that already exists in
SonarQube, so the first apply adopts instead of duplicating. Offline, and WITHOUT a plan:
the addresses are computed from the data files (config/, projects/) the same way the modules
build their for_each keys, and existence + server IDs come from the raw SonarQube data.

  uv run python -m tools.generate.imports
  uv run python -m tools.generate.imports --self-test

Every resource the data produces is sorted into one of:
  import      exists in the raw data and the provider can import it -> imports.tf
  idempotent  exists, cannot be imported, but creating it only re-applies the same state
  new         not in the raw data: a genuinely new object (e.g. a matched binding)
  conflict    exists, cannot be imported, and a create would fail -> exit code 1
Plugins are left out: environments/main/main.tf imports them itself (for_each import block).
The address logic mirrors modules/platform, project-factory, project and views - it is meant
for the one-time bootstrap. The tool prints what the first plan must show (N to import,
idempotent + new to add, 0 to destroy); more adds mean an address did not match
(mise run plan:csv lists them). Checked on 1000 projects: the plan's creates were exactly
the idempotent + new set, and every import block was used.
"""

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

from tools.lib.common import REPORTS, keep_history, load_yaml
from tools.lib.sonar_ids import IDEMPOTENT_CREATE, NO_IMPORTER, import_id

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG = {
    "data": ".",  # repository root: config/ and projects/
    "snapshot": ".bootstrap/raw/sonarqube",
    "out_dir": "environments/main",
    "file_name": "imports.tf",
    "tfvars": "terraform.auto.tfvars.json",  # in out_dir: edition, permission_template_name
}
PROJECT = 'module.project_factory.module.project[{}]'


def idx(key: str) -> str:
    return "[" + json.dumps(key) + "]"


def yaml_files(folder: Path) -> dict[str, dict]:
    """File name without .yaml => decoded file (like the roots' fileset + yamldecode)."""
    return {f.stem: load_yaml(f) for f in sorted(folder.glob("*.yaml"))} if folder.is_dir() else {}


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


def planned(data: Path, tfvars: dict) -> list[tuple[str, str, dict]]:
    """(address, resource type, attribute values) of every resource the data files produce -
    what a plan against an empty state would create. Mirrors the modules' for_each keys."""
    cfg = data / "config"
    edition = tfvars.get("edition", "community")
    conv = load_yaml(cfg / "conventions.yaml")
    inst = load_yaml(cfg / "instance.yaml")
    gates, rules, alm = yaml_files(cfg / "quality_gates"), yaml_files(cfg / "rules"), yaml_files(cfg / "alm")
    profiles = {f"{d.name}/{slug}": p for d in sorted((cfg / "quality_profiles").glob("*/")) for slug, p in yaml_files(d).items()}
    out = []
    add = lambda address, rtype, values: out.append((address, rtype, values))  # noqa: E731

    # ---- modules/platform
    P = "module.platform."
    template = tfvars.get("permission_template_name", "Default template")
    add(f"{P}sonarqube_permission_template.default", "sonarqube_permission_template", {"name": template})
    add(f"{P}sonarqube_permission_template_default.projects", "sonarqube_permission_template_default", {"qualifier": "TRK"})
    for g in conv.get("standard_groups") or {}:
        add(f"{P}sonarqube_permissions.template{idx(g)}", "sonarqube_permissions", {"template_name": template, "group_name": g})
    for slug, g in gates.items():
        add(f"{P}sonarqube_qualitygate.this{idx(slug)}", "sonarqube_qualitygate", {"name": g["name"]})
        for kind, attr in (("groups", "group_name"), ("users", "login_name")):
            for x in (g.get("editors") or {}).get(kind) or []:
                add(f"{P}sonarqube_qualitygate_usergroup_association.this{idx(f'{slug}|{kind[:-1]}:{x}')}",
                    "sonarqube_qualitygate_usergroup_association", {"gatename": g["name"], attr: x})
    for k, r in rules.items():
        add(f"{P}sonarqube_rule.this{idx(k)}", "sonarqube_rule", {"custom_key": k, "template_key": r["template_key"]})
    for pk, p in profiles.items():
        add(f"{P}sonarqube_qualityprofile.this{idx(pk)}", "sonarqube_qualityprofile", {"name": p["name"], "language": p["language"]})
        prules = p.get("rules") or {}
        for rule in prules.get("activate") or {}:
            add(f"{P}sonarqube_qualityprofile_activate_rule.this{idx(f'{pk}|{rule}')}", "sonarqube_qualityprofile_activate_rule", {"rule": rule})
        for rule in prules.get("deactivate") or []:
            add(f"{P}sonarqube_qualityprofile_deactivate_rule.this{idx(f'{pk}|{rule}')}", "sonarqube_qualityprofile_deactivate_rule", {"rule": rule})
        for kind, attr in (("groups", "group_name"), ("users", "login_name")):
            for x in (p.get("editors") or {}).get(kind) or []:
                add(f"{P}sonarqube_qualityprofile_usergroup_association.this{idx(f'{pk}|{kind[:-1]}:{x}')}",
                    "sonarqube_qualityprofile_usergroup_association", {"profile_name": p["name"], attr: x})
    for key in {**(inst.get("settings") or {}), **(tfvars.get("instance_settings") or {})}:
        add(f"{P}sonarqube_setting.this{idx(key)}", "sonarqube_setting", {"key": key})
    for key in inst.get("secured_settings") or []:
        add(f"{P}sonarqube_secured_setting.this{idx(key)}", "sonarqube_secured_setting", {"key": key})
    if inst.get("new_code_period"):
        add(f"{P}sonarqube_new_code_periods.instance[0]", "sonarqube_new_code_periods", dict(inst["new_code_period"]))
    for key in alm:
        add(f"{P}sonarqube_alm_github.this{idx(key)}", "sonarqube_alm_github", {"key": key})

    # ---- modules/project-factory + modules/project (precedence: _team.yml -> project file)
    standard = conv.get("standard_groups") or {}
    gate_names = {slug: g["name"] for slug, g in gates.items()}
    profile_names = {(pk.split("/")[0], pk.split("/", 1)[1]): p["name"] for pk, p in profiles.items()}
    seen = set()
    for f in sorted((data / "projects").glob("*/*.yaml")):  # fileset order; the first file of a key wins
        proj = load_yaml(f)
        if proj["key"] in seen:
            continue
        seen.add(proj["key"])
        team = load_yaml(f.parent / "_team.yml") if (f.parent / "_team.yml").exists() else {}
        layers = [team, proj]
        last = lambda attr: next((x[attr] for x in reversed(layers) if x.get(attr) is not None), None)  # noqa: E731
        merged = lambda attr: {k: v for x in layers for k, v in (x.get(attr) or {}).items()}  # noqa: E731
        key = proj["key"]
        pre = PROJECT.format(json.dumps(key)) + "."
        excluded = {g for x in layers for g in x.get("exclude_standard_groups") or []}
        add(f"{pre}sonarqube_project.this", "sonarqube_project", {"project": key})
        if gate := last("quality_gate"):
            add(f"{pre}sonarqube_qualitygate_project_association.this[0]", "sonarqube_qualitygate_project_association",
                {"projectkey": key, "gatename": gate_names.get(gate, gate)})
        for lang, slug in merged("quality_profiles").items():
            add(f"{pre}sonarqube_qualityprofile_project_association.this{idx(lang)}", "sonarqube_qualityprofile_project_association",
                {"project": key, "language": lang, "quality_profile": profile_names.get((lang, slug), slug)})
        for g in {**standard, **merged("group_roles")}:
            if g not in excluded:
                add(f"{pre}sonarqube_permissions.groups{idx(g)}", "sonarqube_permissions", {"project_key": key, "group_name": g})
        for u in merged("user_roles"):
            add(f"{pre}sonarqube_permissions.users{idx(u)}", "sonarqube_permissions", {"project_key": key, "login_name": u})
        for name in merged("links"):
            add(f"{pre}sonarqube_project_links.this{idx(name)}", "sonarqube_project_links", {"project_key": key, "name": name})
        if branch := last("main_branch"):
            add(f"{pre}sonarqube_project_main_branch.this[0]", "sonarqube_project_main_branch", {"project": key, "name": branch})
        if ncp := last("new_code_period"):
            add(f"{pre}sonarqube_new_code_periods.this[0]", "sonarqube_new_code_periods", {"project": key, **ncp})
        if (b := last("binding")) and edition != "community":
            add(f"{pre}sonarqube_github_binding.this[0]", "sonarqube_github_binding", {"project": key, "repository": b["repository"]})

    # ---- modules/views (edition-gated like environments/main locals.features)
    if edition != "community":
        for k in yaml_files(cfg / "applications"):
            add(f"module.views.sonarqube_application.this{idx(k)}", "sonarqube_application", {"key": k})
    if edition in ("enterprise", "datacenter"):
        for k in yaml_files(cfg / "portfolios"):
            add(f"module.views.sonarqube_portfolio.this{idx(k)}", "sonarqube_portfolio", {"key": k})
    return out


def classify(creates: list[tuple[str, str, dict]], snap: Snapshot) -> dict[str, list]:
    out = {"import": [], "idempotent": [], "new": [], "conflict": []}
    for address, rtype, values in creates:
        exists, server_id = snap.lookup(rtype, values)
        iid = import_id(rtype, values, server_id) if exists else None
        if not exists:
            out["new"].append(address)
        elif iid and rtype not in NO_IMPORTER:
            out["import"].append((address, iid))
        elif rtype in IDEMPOTENT_CREATE:
            out["idempotent"].append(address)
        else:
            out["conflict"].append(address)
    return out


def render(imports: list[tuple[str, str]]) -> str:
    header = "# GENERATED by tools/generate/imports.py - apply once, then delete this file.\n"
    return header + "".join(f"\nimport {{\n  to = {to}\n  id = {json.dumps(iid)}\n}}\n" for to, iid in imports)


def self_test() -> None:
    import tempfile
    from tools.lib.common import dump_yaml
    snap = Snapshot({
        "projects.json": [{"key": "A:x", "quality_gate": {"name": "Gate G", "default": False}, "quality_profiles": [{"name": "P", "language": "java"}],
                           "links": [{"id": "L1", "name": "Docs"}], "branches": [{"name": "main"}], "binding": None}],
        "quality_gates.json": [{"name": "Gate G"}], "quality_profiles.json": [{"name": "P", "language": "java", "key": "PK"}],
        "permissions.json": {"templates": [{"name": "T", "id": "T1"}]}, "rules.json": [],
        "instance.json": {"settings": [{"key": "sonar.a"}], "secured_set": []}, "alm.json": {"github": [{"key": "gh"}]},
    })
    files = {
        "config/conventions.yaml": {"permission_sets": {"dev": ["user"]}, "standard_groups": {"Devs": "dev", "Ops": "dev"}, "standard_tags": []},
        "config/instance.yaml": {"settings": {"sonar.a": "1"}, "plugins": ["x"]},
        "config/quality_gates/g.yaml": {"name": "Gate G", "editors": {"groups": ["Leads"]}},
        "config/quality_profiles/java/p.yaml": {"name": "P", "language": "java", "rules": {"activate": {"java:S1": {}}}},
        "config/alm/gh.yaml": {"url": "u", "app_id": "1", "client_id": "c"},
        "projects/s1/_team.yml": {"quality_gate": "g", "user_roles": {"ci": "dev"}},
        "projects/s1/A_x.yaml": {"key": "A:x", "name": "X", "quality_profiles": {"java": "p"}, "links": {"Docs": "https://x.acme.example"},
                                 "main_branch": "main", "exclude_standard_groups": ["Ops"],
                                 "binding": {"alm": "gh", "repository": "acme/x"}},
        "projects/s1/A_new.yaml": {"key": "A:new", "name": "New"},
    }
    with tempfile.TemporaryDirectory() as tmp:
        for rel, data in files.items():
            Path(tmp, rel).parent.mkdir(parents=True, exist_ok=True)
            Path(tmp, rel).write_text(dump_yaml(data))
        creates = planned(Path(tmp), {"edition": "developer", "permission_template_name": "T"})
    addrs = {a for a, _, _ in creates}
    x = PROJECT.format('"A:x"') + "."
    assert f"{x}sonarqube_permissions.groups[\"Devs\"]" in addrs and f"{x}sonarqube_permissions.groups[\"Ops\"]" not in addrs, "standard groups minus excluded"
    assert f"{x}sonarqube_permissions.users[\"ci\"]" in addrs, "team layer applies"
    assert 'module.platform.sonarqube_qualitygate_usergroup_association.this["g|group:Leads"]' in addrs
    assert 'module.platform.sonarqube_qualityprofile_activate_rule.this["java/p|java:S1"]' in addrs
    assert not any("sonarqube_plugin" in a for a in addrs), "plugins are imported by main.tf itself"
    r = classify(creates, snap)
    imported = dict(r["import"])
    assert imported[f"{x}sonarqube_project.this"] == "A:x?retrieve_badge_token=false"
    assert imported[f"{x}sonarqube_qualitygate_project_association.this[0]"] == "Gate G/A:x", "gate by name, from the team layer"
    assert imported[f"{x}sonarqube_qualityprofile_project_association.this[\"java\"]"] == "P/A:x/java"
    assert imported[f"{x}sonarqube_project_links.this[\"Docs\"]"] == "L1/A:x"
    assert imported["module.platform.sonarqube_qualityprofile.this[\"java/p\"]"] == "PK"
    assert imported["module.platform.sonarqube_permission_template.default"] == "T1"
    assert imported["module.platform.sonarqube_setting.this[\"sonar.a\"]"] == "sonar.a"
    new = set(r["new"])
    assert PROJECT.format('"A:new"') + ".sonarqube_project.this" in new and f"{x}sonarqube_github_binding.this[0]" in new, r["new"]
    assert r["conflict"] == ['module.platform.sonarqube_alm_github.this["gh"]'], r["conflict"]
    assert f"{x}sonarqube_permissions.groups[\"Devs\"]" in r["idempotent"], "A:x has ':' - its permission ID cannot be expressed"
    assert 'to = module.platform.sonarqube_qualityprofile.this["java/p"]\n  id = "PK"' in render(r["import"])
    print("self-test ok")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", default=CONFIG["data"], help="directory with config/ and projects/ (default: %(default)s)")
    p.add_argument("--snapshot", default=CONFIG["snapshot"], help="raw SonarQube data (default: %(default)s)")
    p.add_argument("--out-dir", default=CONFIG["out_dir"], help="root module directory (default: %(default)s)")
    p.add_argument("--self-test", action="store_true", help="run built-in checks and exit")
    args = p.parse_args()
    if args.self_test:
        return self_test()

    out_dir = Path(args.out_dir)
    tfvars_file = out_dir / CONFIG["tfvars"]
    tfvars = json.loads(tfvars_file.read_text()) if tfvars_file.exists() else {}
    snap = Snapshot({f.name: json.loads(f.read_text()) for f in Path(args.snapshot).glob("*.json")})
    result = classify(planned(Path(args.data), tfvars), snap)
    path = out_dir / CONFIG["file_name"]
    path.write_text(render(result["import"]))
    print(f"wrote {path}")
    audit = REPORTS / "imports.csv"  # every resource and what happens to it in the first apply
    audit.parent.mkdir(parents=True, exist_ok=True)
    with audit.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["class", "address", "import_id"])
        w.writerows([("import", a, iid) for a, iid in result["import"]] + [(k, a, "") for k in ("idempotent", "new", "conflict") for a in result[k]])
    keep_history(audit)
    print(f"audit: {audit}")
    print(", ".join(f"{len(v)} {k}" for k, v in result.items()))
    for kind in ("new", "conflict"):
        types = Counter(a.rsplit(".", 2)[-2].split("[")[0] if "." in a else a for a in result[kind])
        if types:
            print(f"  {kind}: " + ", ".join(f"{n} {t}" for t, n in types.most_common()))
    print(f"Expected first plan: {len(result['import'])} to import (+ the plugins main.tf imports), "
          f"{len(result['idempotent']) + len(result['new'])} to add (idempotent + new), 0 to destroy. "
          "More adds = an address did not match: mise run plan:csv, filter change = create.")
    if result["conflict"]:
        print("\nCONFLICT - exist in SonarQube but cannot be imported; the apply would fail on these:", file=sys.stderr)
        for a in result["conflict"]:
            print(f"  {a}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
