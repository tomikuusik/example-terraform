"""Write `import` blocks for every object the data files describe that already exists in
SonarQube, so the first apply adopts instead of duplicating. Offline, and WITHOUT a plan:
the addresses are computed from the model sonar-iac-bootstrap generate-config wrote the data from (.bootstrap/<source>/derived/model.json)
and the root's platform data (base + its own), with the module names the data files got, and existence + server IDs
come from the raw SonarQube data.

  uv run sonar-iac-bootstrap generate-imports [--env ENV]

An environment other than the source (source_environment of the settings, default: the main one) shares the data
files, so it is only adopted: the objects of the source's model whose file is in data/ (not the source's own team
folders), looked up in its own raw data (.bootstrap/<env>/raw/sonarqube), written to its own root. No data file is
written for it; the main environment, when it is not the source (SQ-168), gets its own host and URL settings from
its fetch into its terraform.auto.tfvars.json. The projects generate-config --into wrote into its own folders
(SQ-159) are added from its own workspace's model and written.json, every staged run's. An address a `moved` block
of the root's moved_unmanaged.tf moves out of the catch-all (SQ-170) is in the state already: it gets no import.

Every resource the data produces is sorted into one of:
  import      exists in the raw data and the provider can import it -> imports.tf
  idempotent  exists, cannot be imported, but creating it only re-applies the same state
  new         not in the raw data: a genuinely new object (e.g. a matched binding)
  conflict    exists, cannot be imported, and a create would fail -> exit code 1
The resource kinds - where each one's instances are, whether one exists, its import ID - are the registry in
resources.py; it mirrors the data folders and the modules, and is meant for the one-time bootstrap. The tool prints what the first plan must show (N to import,
idempotent + new to add, 0 to destroy); more adds mean an address did not match
(mise run plan:csv lists them). Checked on 1000 projects: the plan's creates were exactly
the idempotent + new set, and every import block was used. On SonarQube 26.11 (2200 projects)
the imports of settings failed (they are created instead); grants to mixed-case logins can be
neither imported nor created, so generate leaves them out.
"""

import argparse
import csv
import json
import re
import sys
from collections import Counter
from itertools import groupby
from pathlib import Path, PurePosixPath
from typing import Any

from sonar_iac import folders
from sonar_iac.command import Command
from sonar_iac.common import Json, keep_history
from sonar_iac.config import Config
from sonar_iac.hcl import ident, string
from sonar_iac.platform import ENV_FILE, load_platform
from sonar_iac_bootstrap.generate.config.hcl import Layout, module_names, out_file
from sonar_iac_bootstrap.generate.config.write import over, own_values, read_own, split_host, write_own
from sonar_iac_bootstrap.generate.resources import BY_TYPE, KINDS, Item, ProjectItem, Scope
from sonar_iac_bootstrap.lib.snapshot import Snapshot
from sonar_iac_bootstrap.settings import source
from sonar_iac_bootstrap.workspace import Workspace

IMPORTS = "imports.tf"
PLATFORM = "module.platform."


def project_address(team: str, module: str) -> str:
    """The prefix of a project's resources: module.team_<team>.module.<module>."""
    return f"module.team_{ident(team)}.module.{module}"


def objects(model: dict[str, Json], tfvars: Json, written: Json | None = None, own: set[str] = set()) -> dict[Scope, list[tuple[str, Any]]]:
    """Per scope: (address prefix, object) of everything the data produce resources for. Mirrors the data folders'
    module names. written (generate-config's written.json): only the objects that run wrote, and the platform only
    if it wrote the platform data (else it is onboarded already). own: the views in the root's own folders
    (module.own_applications, module.own_portfolios)."""
    every = module_names(model)
    only = None if written is None else set(written["paths"])
    mods = {k: {p: m for p, m in v.items() if only is None or p in only} for k, v in every.items()}
    gate_names = {PurePosixPath(p).stem: model[p]["name"] for p in every["quality_gates"]}
    profile_names = {(model[p]["language"], PurePosixPath(p).stem): model[p]["name"] for p in every["quality_profiles"]}
    out: dict[Scope, list[tuple[str, Any]]] = {Scope.PLATFORM: [(PLATFORM, tfvars)] if written is None or written["platform"] else []}
    for scope, root in ((Scope.GATE, "gates"), (Scope.PROFILE, "profiles"), (Scope.APPLICATION, "applications"), (Scope.PORTFOLIO, "portfolios")):
        out[scope] = [(f"module.{'own_' * (path in own)}{root}.module.{m}.", Item(path, model[path])) for path, m in mods[scope.value].items()]
    out[Scope.PROJECT] = [
        (project_address(folder, m) + ".", ProjectItem([model.get(f"data/projects/{folder}/_team.yml") or {}, model[path]], tfvars, gate_names, profile_names))
        for k, members in mods.items() if k.startswith("projects/") for folder in [k.split("/", 1)[1]] for path, m in members.items()]
    return out


def planned(model: dict[str, Json], tfvars: Json, written: Json | None = None, own: set[str] = set()) -> list[tuple[str, str, Json]]:
    """(address, resource type, attribute values) of every resource the data produce - what a plan against an
    empty state would create: each object of a scope through the kinds of that scope, in the registry's order."""
    scopes = objects(model, tfvars, written, own)
    return [(f"{prefix}{kind.type}.{kind.name}{index}", kind.type, values)
            for scope, kinds in groupby(KINDS, key=lambda k: k.scope) for group in [list(kinds)]
            for prefix, obj in scopes[scope] for kind in group for index, values in kind.instances(obj)]


def in_data(cfg: Config, model: dict[str, Json]) -> Json:
    """written.json for a root that has data/ only: every object of the model whose file is in data/, not in the
    source's own team folders."""
    mods, layout = module_names(model), Layout.of(cfg)
    return {"platform": True, "paths": sorted(p for v in mods.values() for p in v if (cfg.root / out_file(p, mods, layout)).exists())}


def own_views(root: Path, model: dict[str, Json]) -> set[str]:
    """The model's views whose file is in the root's own applications/ or portfolios/ (SQ-171)."""
    mods = module_names(model)
    return {p for k in ("applications", "portfolios") for p, m in mods[k].items() if (root / k / f"{m}.tf").exists()}


def classify(creates: list[tuple[str, str, Json]], snap: Snapshot) -> dict[str, list[Any]]:
    out: dict[str, list[Any]] = {"import": [], "idempotent": [], "new": [], "conflict": []}
    for address, rtype, values in creates:
        kind = BY_TYPE[rtype]
        exists, server_id = kind.exists(snap, values)
        iid = kind.import_id(values, server_id) if exists else None
        if not exists:
            out["new"].append(address)
        elif iid and kind.importer:
            out["import"].append((address, iid))
        elif kind.idempotent_create:
            out["idempotent"].append(address)
        else:
            out["conflict"].append(address)
    return out


def only_creates(result: dict[str, list[Any]], plan: Json) -> tuple[dict[str, list[Any]], list[str]]:
    """Keep only what the plan wants to CREATE - for a root that already has a state (e.g. after
    moved/forgotten blocks dropped an old provider): the rest is managed already. Also returns
    the planned creates this generator does not know (not covered - check them)."""
    creates = {rc["address"] for rc in plan.get("resource_changes", []) if rc.get("mode") == "managed" and rc["change"]["actions"] == ["create"]}
    addr = lambda x: x[0] if isinstance(x, tuple) else x
    kept = {k: [x for x in v if addr(x) in creates] for k, v in result.items()}
    known = {addr(x) for v in result.values() for x in v}
    return kept, sorted(creates - known)


def render(imports: list[tuple[str, str]]) -> str:
    return "\n".join(f"import {{\n  to = {to}\n  id = {string(iid)}\n}}\n" for to, iid in imports)


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--env", help="environment to adopt: its raw data is read, its root gets imports.tf (default: main_environment of the configuration)")
    p.add_argument("--model", help="the model generate-config wrote (default: <bootstrap_dir>/<source environment>/derived/model.json)")
    p.add_argument("--snapshot", help="raw SonarQube data (default: <bootstrap_dir>/<env>/raw/sonarqube)")
    p.add_argument("--settings", help="bootstrap settings, for source_environment (default: bootstrap_settings of the configuration)")
    p.add_argument("--only-creates", metavar="PLAN_JSON",
                   help="root with an existing state (e.g. after moved/forgotten blocks): import only what this plan wants to create")


def run(args: argparse.Namespace, cfg: Config) -> None:
    env = cfg.environment_name(args.env)
    src = source(cfg, args.settings)
    ws, origin = Workspace.of(cfg, env), Workspace.of(cfg, src)
    tfvars = load_platform(cfg, env)
    snapshot = Path(args.snapshot) if args.snapshot else ws.snapshot
    model = Path(args.model) if args.model else origin.model
    if not model.exists():
        sys.exit(f"no model at {model}: generate-config of {src} writes it, and the addresses of every environment come from it"
                 + ("" if env == src else f" - bootstrap {src} first"))
    if not list(snapshot.glob("*.json")):
        sys.exit(f"no raw SonarQube data in {snapshot}: run fetch for {env} first")
    snap = Snapshot.load(snapshot)
    written, data = model.with_name(origin.written.name), json.loads(model.read_text())
    staged = (json.loads(written.read_text()) if written.exists() else None) if env == src else in_data(cfg, data)
    if env == cfg.main_environment != src:
        write_own(cfg, ws, env, over(over(split_host(read_own(cfg, src))[0], read_own(cfg, env)), own_values(snap)))
        print(f"wrote {src}'s platform data, with {env}'s own host and URLs, into {cfg.environment(env) / ENV_FILE}")
        tfvars = load_platform(cfg, env)
    root = cfg.environment(env)
    creates = planned(data, tfvars, staged, own_views(root, data))
    if env != src and ws.model.exists():
        creates += planned(own := json.loads(ws.model.read_text()), tfvars, json.loads(ws.written.read_text()), own_views(root, own))
    result = classify(creates, snap)
    moved = cfg.environment(env) / folders.MOVED_UNMANAGED
    if targets := set(re.findall(r"^  to   = (.+)$", moved.read_text(), re.M)) if moved.exists() else set():
        result["import"] = [x for x in result["import"] if x[0] not in targets]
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
