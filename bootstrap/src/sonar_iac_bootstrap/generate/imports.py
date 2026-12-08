"""Write `import` blocks for every object the data files describe that already exists in
SonarQube, so the first apply adopts instead of duplicating. Offline, and WITHOUT a plan:
the addresses are computed from the model sonar-iac-bootstrap generate-config wrote the data from (.bootstrap/derived/model.json)
and the root's platform data (base + its own), with the module names the data files got, and existence + server IDs
come from the raw SonarQube data.

  uv run sonar-iac-bootstrap generate-imports

Every resource the data produces is sorted into one of:
  import      exists in the raw data and the provider can import it -> imports.tf
  idempotent  exists, cannot be imported, but creating it only re-applies the same state
  new         not in the raw data: a genuinely new object (e.g. a matched binding)
  conflict    exists, cannot be imported, and a create would fail -> exit code 1
The address logic mirrors the data folders and modules/project - it is meant
for the one-time bootstrap. The tool prints what the first plan must show (N to import,
idempotent + new to add, 0 to destroy); more adds mean an address did not match
(mise run plan:csv lists them). Checked on 1000 projects: the plan's creates were exactly
the idempotent + new set, and every import block was used. On SonarQube 26.11 (2200 projects)
the imports of settings failed (they are created instead); grants to mixed-case logins can be
neither imported nor created, so generate leaves them out.
"""

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

from sonar_iac.command import Command
from sonar_iac.common import Json, keep_history
from sonar_iac.config import Config
from sonar_iac.hcl import ident, string
from sonar_iac.platform import load_platform
from sonar_iac_bootstrap.generate.config.hcl import module_names
from sonar_iac_bootstrap.lib.snapshot import project_period
from sonar_iac_bootstrap.lib.sonar_ids import IDEMPOTENT_CREATE, NO_IMPORTER, import_id
from sonar_iac_bootstrap.workspace import Workspace

IMPORTS = "imports.tf"  # in the environment's root
PLATFORM = "module.platform."


def idx(key: str) -> str:
    return "[" + string(key) + "]"


def project_address(team: str, module: str) -> str:
    """The prefix of a project's resources: module.team_<team>.module.<module>."""
    return f"module.team_{ident(team)}.module.{module}"


class Snapshot:
    """Lookups 'does this object exist, and what is its server-side ID'."""

    def __init__(self, snap: Json):
        self.projects = {p["key"]: p for p in snap["projects.json"]}
        self.gates = {g["name"] for g in snap["quality_gates.json"]}
        self.profiles = {(p["name"], p["language"]): p["key"] for p in snap["quality_profiles.json"]}
        self.templates = {t["name"]: t["id"] for t in snap["permissions.json"]["templates"]}
        inst = snap["instance.json"]
        self.settings = {s["key"] for s in inst["settings"] if not s.get("inherited")}
        self.secured = set(inst.get("secured_set", []))
        self.alm = {a["key"] for items in snap["alm.json"].values() for a in items}
        self.views = {v["key"] for v in snap.get("applications.json", []) + snap.get("portfolios.json", [])}

    def lookup(self, rtype: str, v: Json) -> tuple[bool, str | None]:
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
            case "sonarqube_permission_template_default":
                return True, None
            case "sonarqube_setting":
                return v["key"] in self.settings, None
            case "sonarqube_secured_setting":
                return v["key"] in self.secured, None
            case "sonarqube_new_code_periods":
                return (p is not None and project_period(p) is not None) if v.get("project") else True, None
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
            case "sonarqube_permissions" | "sonarqube_qualityprofile_usergroup_association" \
                    | "sonarqube_qualityprofile_activate_rule" | "sonarqube_qualityprofile_deactivate_rule":
                return True, None  # re-applying is harmless whether or not it exists
        return False, None


def planned(model: dict[str, Json], tfvars: Json, written: Json | None = None) -> list[tuple[str, str, Json]]:
    """(address, resource type, attribute values) of every resource the data produce - what a plan against an
    empty state would create. Mirrors the data folders' module names and the modules' for_each keys.
    written (generate/config's written.json): only the objects that run wrote, and the platform only if it wrote it."""
    conv = inst = tfvars  # the platform data: the root module's variables
    alm = tfvars.get("alm") or {}
    every = module_names(model)
    only = None if written is None else set(written["paths"])
    mods = {k: {p: m for p, m in v.items() if only is None or p in only} for k, v in every.items()}
    out = []
    add = lambda address, rtype, values: out.append((address, rtype, values))  # noqa: E731
    # the platform resources only if that run wrote the platform data (else they are onboarded already)
    padd = add if written is None or written["platform"] else lambda *_: None  # noqa: E731

    P = PLATFORM
    template = tfvars.get("permission_template_name", "Default template")
    padd(f"{P}sonarqube_permission_template.default", "sonarqube_permission_template", {"name": template})
    padd(f"{P}sonarqube_permission_template_default.projects", "sonarqube_permission_template_default", {"qualifier": "TRK"})
    for g in conv.get("standard_groups") or {}:
        padd(f"{P}sonarqube_permissions.template{idx(g)}", "sonarqube_permissions", {"template_name": template, "group_name": g})
    for path, m in mods["quality_gates"].items():
        add(f"module.gates.module.{m}.sonarqube_qualitygate.this", "sonarqube_qualitygate", {"name": model[path]["name"]})
    for path, m in mods["quality_profiles"].items():
        p = model[path]
        pre = f"module.profiles.module.{m}."
        add(f"{pre}sonarqube_qualityprofile.this", "sonarqube_qualityprofile", {"name": p["name"], "language": p["language"]})
        for kind, attr in (("groups", "group_name"), ("users", "login_name")):
            for x in (p.get("editors") or {}).get(kind) or []:
                add(f"{pre}sonarqube_qualityprofile_usergroup_association.this{idx(f'{kind[:-1]}:{x}')}",
                    "sonarqube_qualityprofile_usergroup_association", {"profile_name": p["name"], attr: x})
        rules = p.get("rules") or {}
        for rule in rules.get("activate") or {}:
            add(f"{pre}sonarqube_qualityprofile_activate_rule.this{idx(rule)}", "sonarqube_qualityprofile_activate_rule", {"rule": rule})
        for rule in rules.get("deactivate") or []:
            add(f"{pre}sonarqube_qualityprofile_deactivate_rule.this{idx(rule)}", "sonarqube_qualityprofile_deactivate_rule", {"rule": rule})
    for key in inst.get("settings") or {}:
        padd(f"{P}sonarqube_setting.this{idx(key)}", "sonarqube_setting", {"key": key})
    for kind, name in (("multi_settings", "multi"), ("field_settings", "fields")):
        for key in inst.get(kind) or {}:
            padd(f"{P}sonarqube_setting.{name}{idx(key)}", "sonarqube_setting", {"key": key})
    for key in inst.get("secured_setting_keys") or []:
        padd(f"{P}sonarqube_secured_setting.this{idx(key)}", "sonarqube_secured_setting", {"key": key})
    if inst.get("new_code_period"):
        padd(f"{P}sonarqube_new_code_periods.instance[0]", "sonarqube_new_code_periods", dict(inst["new_code_period"]))
    for key in (k for k, v in alm.items() if v.get("managed", True)):
        padd(f"{P}sonarqube_alm_github.this{idx(key)}", "sonarqube_alm_github", {"key": key})

    standard = conv.get("standard_groups") or {}
    gate_names = {PurePosixPath(p).stem: model[p]["name"] for p in every["quality_gates"]}
    profile_names = {(model[p]["language"], PurePosixPath(p).stem): model[p]["name"] for p in every["quality_profiles"]}
    teams = [(k.split("/", 1)[1], path, m) for k, members in mods.items() if k.startswith("projects/") for path, m in members.items()]
    for folder, path, m in teams:
        proj = model[path]
        layers = [model.get(f"data/projects/{folder}/_team.yml") or {}, proj]
        last = lambda attr: next((x[attr] for x in reversed(layers) if attr in x), None)  # noqa: E731
        merged = lambda attr: {k: v for x in layers for k, v in (x.get(attr) or {}).items()}  # noqa: E731
        key = proj["key"]
        pre = project_address(folder, m) + "."
        excluded = {g for x in layers for g in x.get("exclude_standard_groups") or []}
        add(f"{pre}sonarqube_project.this", "sonarqube_project", {"project": key})
        if gate := last("quality_gate"):
            add(f"{pre}sonarqube_qualitygate_project_association.this[0]", "sonarqube_qualitygate_project_association",
                {"projectkey": key, "gatename": gate_names.get(gate, gate)})
        for lang, slug in merged("quality_profiles").items():
            add(f"{pre}sonarqube_qualityprofile_project_association.this{idx(lang)}", "sonarqube_qualityprofile_project_association",
                {"project": key, "language": lang, "quality_profile": profile_names.get((lang, slug), slug)})
        # Like modules/project: not granted where SonarQube does not list them (codeviewer + user on a public
        # project, architectureadmin anywhere); a grant of only those is left out.
        implicit = ({"codeviewer", "user"} if last("visibility") == "public" else set()) | {"architectureadmin"}
        granted = lambda set_name: set((conv.get("permission_sets") or {}).get(set_name, [])) - implicit  # noqa: E731
        for g, set_name in {**standard, **merged("group_roles")}.items():
            if g not in excluded and granted(set_name):
                add(f"{pre}sonarqube_permissions.groups{idx(g)}", "sonarqube_permissions", {"project_key": key, "group_name": g})
        for u, set_name in merged("user_roles").items():
            if granted(set_name):
                add(f"{pre}sonarqube_permissions.users{idx(u)}", "sonarqube_permissions", {"project_key": key, "login_name": u})
        for name in merged("links"):
            add(f"{pre}sonarqube_project_links.this{idx(name)}", "sonarqube_project_links", {"project_key": key, "name": name})
        if branch := last("main_branch"):
            add(f"{pre}sonarqube_project_main_branch.this[0]", "sonarqube_project_main_branch", {"project": key, "name": branch})
        if ncp := last("new_code_period"):
            add(f"{pre}sonarqube_new_code_periods.this[0]", "sonarqube_new_code_periods", {"project": key, **ncp})
        if b := last("binding"):
            add(f"{pre}sonarqube_github_binding.this[0]", "sonarqube_github_binding", {"project": key, "repository": b["repository"]})

    for kind, rtype in (("applications", "sonarqube_application"), ("portfolios", "sonarqube_portfolio")):
        for path, m in mods[kind].items():
            add(f"module.{kind}.module.{m}.{rtype}.this", rtype, {"key": PurePosixPath(path).stem})
    return out


def classify(creates: list[tuple[str, str, Json]], snap: Snapshot) -> dict[str, list[Any]]:
    out: dict[str, list[Any]] = {"import": [], "idempotent": [], "new": [], "conflict": []}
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


def only_creates(result: dict[str, list[Any]], plan: Json) -> tuple[dict[str, list[Any]], list[str]]:
    """Keep only what the plan wants to CREATE - for a root that already has a state (e.g. after
    moved/forgotten blocks dropped an old provider): the rest is managed already. Also returns
    the planned creates this generator does not know (not covered - check them)."""
    creates = {rc["address"] for rc in plan.get("resource_changes", []) if rc.get("mode") == "managed" and rc["change"]["actions"] == ["create"]}
    addr = lambda x: x[0] if isinstance(x, tuple) else x  # noqa: E731
    kept = {k: [x for x in v if addr(x) in creates] for k, v in result.items()}
    known = {addr(x) for v in result.values() for x in v}
    return kept, sorted(creates - known)


def render(imports: list[tuple[str, str]]) -> str:
    return "\n".join(f"import {{\n  to = {to}\n  id = {string(iid)}\n}}\n" for to, iid in imports)


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--model", help="the model generate-config wrote (default: <bootstrap_dir>/derived/model.json)")
    p.add_argument("--snapshot", help="raw SonarQube data (default: <bootstrap_dir>/raw/sonarqube)")
    p.add_argument("--env", help="environment whose root gets imports.tf (default: main_environment of the configuration)")
    p.add_argument("--only-creates", metavar="PLAN_JSON",
                   help="root with an existing state (e.g. after moved/forgotten blocks): import only what this plan wants to create")


def run(args: argparse.Namespace, cfg: Config) -> None:
    ws, env = Workspace.of(cfg), args.env or cfg.main_environment
    tfvars = load_platform(cfg, env)
    snap = Snapshot({f.name: json.loads(f.read_text()) for f in (Path(args.snapshot) if args.snapshot else ws.snapshot).glob("*.json")})
    model = Path(args.model) if args.model else ws.model
    written = model.with_name(ws.written.name)
    result = classify(planned(json.loads(model.read_text()), tfvars,
                              json.loads(written.read_text()) if written.exists() else None), snap)
    uncovered: list[str] = []
    if args.only_creates:
        result, uncovered = only_creates(result, json.loads(Path(args.only_creates).read_text()))
        print(f"--only-creates {args.only_creates}: kept what that plan creates")
    path = cfg.environment(env) / IMPORTS
    path.write_text(render(result["import"]))
    print(f"wrote {path}")
    audit = ws.reports / "imports.csv"
    audit.parent.mkdir(parents=True, exist_ok=True)
    with audit.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["class", "address", "import_id"])
        w.writerows([("import", a, iid) for a, iid in result["import"]] + [(k, a, "") for k in ("idempotent", "new", "conflict") for a in result[k]]
                    + [("planned create, not covered by the generator", a, "") for a in uncovered])
    keep_history(audit)
    print(f"audit: {audit}")
    print(", ".join(f"{len(v)} {k}" for k, v in result.items()))
    for kind in ("new", "conflict"):
        types = Counter(a.rsplit(".", 2)[-2].split("[")[0] if "." in a else a for a in result[kind])
        if types:
            print(f"  {kind}: " + ", ".join(f"{n} {t}" for t, n in types.most_common()))
    print(f"Expected first plan: {len(result['import'])} to import, "
          f"{len(result['idempotent']) + len(result['new'])} to add (idempotent + new), 0 to destroy. "
          "More adds = an address did not match: mise run plan:csv, filter change = create.")
    if uncovered:
        print(f"\nNOT COVERED ({len(uncovered)}) - the plan creates these, the generator does not know them (no import); check: {audit}")
        for a in uncovered[:20]:
            print(f"  {a}")
    if result["conflict"]:
        print("\nCONFLICT - exist in SonarQube but cannot be imported; the apply would fail on these:", file=sys.stderr)
        for a in result["conflict"]:
            print(f"  {a}", file=sys.stderr)
        sys.exit(1)


COMMAND = Command("generate-imports", "Write imports.tf for every object of the data files that exists in SonarQube", arguments, run, __doc__)
