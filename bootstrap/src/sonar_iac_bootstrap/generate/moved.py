"""Generate `moved` (and, where needed, `import` + `removed`) blocks for resources that already
exist in state but whose ADDRESS changes - a refactor, a module restructure, or taking over
another root's state - so the plan destroys nothing.

Input is one plan: `tofu show -json plan.tfplan` of the NEW code against the EXISTING state
(to take over another root's state, copy that state into the root first). Every instance the
plan wants to delete is matched to one it wants to create or import (a catch-all project), by type + IDENTITY from a rules
file (bootstrap/src/sonar_iac_bootstrap/generate/moved_rules.toml: which attributes make two instances the same real object),
never by address. Then:
  * no force-new attribute differs -> `moved`                                  (moved.tf)
  * a force-new attribute differs  -> `import` + `removed { destroy = false }` (moved_imports.tf - imports.tf belongs to sonar-iac-bootstrap generate-imports);
                                      `removed` alone when the partner is imported already or the rule has forget_on_change
  * no single partner found        -> reported, nothing generated, exit 1
Generated blocks live between BEGIN/END markers; the rest of both files is kept.

  tofu -chdir=<root> plan -out=plan.tfplan && tofu -chdir=<root> show -json plan.tfplan > <root>/plan.json
  uv run sonar-iac-bootstrap moved [--env <env>] [--plan plan.json] [--rules my_rules.toml] [--dry-run]

Same tool as sonarqube-iac-example-2/tools/gen_moved.py (copied, defaults adapted).
"""

import argparse
import json
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from sonar_iac.command import Command
from sonar_iac.common import Json, keep_history
from sonar_iac.config import Config
from sonar_iac.hcl import string
from sonar_iac_bootstrap.workspace import Workspace

RULES_FILE = Path(__file__).with_name("moved_rules.toml")
BEGIN = "# BEGIN bootstrap/generate/moved.py\n"
END = "# END bootstrap/generate/moved.py\n"
RULE_KEYS = {"identity", "force_new", "import_id", "import_id_reject", "resolve", "forget_on_change"}


@dataclass
class Moves:
    moved: list[tuple[str, str]] = field(default_factory=list)
    imports: list[tuple[str, str, str, list[str]]] = field(default_factory=list)
    removed: set[str] = field(default_factory=set)
    forgotten: dict[str, str] = field(default_factory=dict)
    unmatched: list[str] = field(default_factory=list)


def load_rules(path: str | Path) -> tuple[Json, list[Json]]:
    """(rules per type, [[forget]] rules)."""
    data = tomllib.loads(Path(path).read_text())
    types, forget = data.get("types", {}), data.get("forget", [])
    for rtype, rule in types.items():
        if unknown := set(rule) - RULE_KEYS:
            sys.exit(f"{path}: [types.{rtype}] has unknown keys {sorted(unknown)} (allowed: {sorted(RULE_KEYS)})")
        if not rule.get("identity"):
            sys.exit(f"{path}: [types.{rtype}] needs a non-empty identity")
    for f in forget:
        if set(f) - {"type", "provider", "where"} or not ({"type", "provider"} & set(f)):
            sys.exit(f"{path}: a [[forget]] takes `type` and/or `provider` (+ optional `where`), got {f}")
    return types, forget


def forget_rule(forget: list[Json], rc: Json) -> str | None:
    """The first [[forget]] rule matching this delete, as text (None = none). `type` and
    `provider` are regexes on the resource type / provider address, `where` regexes on the
    old attribute values; every key a rule has must match."""
    before = rc["change"].get("before") or {}
    for f in forget:
        if ("type" in f and not re.fullmatch(f["type"], rc["type"])) \
                or ("provider" in f and not re.fullmatch(f["provider"], rc.get("provider_name", ""))):
            continue
        if all(re.fullmatch(rx, str(before.get(attr) or "")) for attr, rx in f.get("where", {}).items()):
            return ", ".join(f"{k}={v}" for k, v in f.items())
    return None


def first(values: Json, expr: str) -> tuple[str, str]:
    """"a|b|c" -> (name, value) of the first non-empty attribute, else ("", "")."""
    for name in expr.split("|"):
        if values.get(name) not in (None, "", [], {}):
            return name, values[name]
    return "", ""


def resolved(rule: Json, values: Json, prior: list[Json]) -> Json:
    v = dict(values)
    for attr, r in rule.get("resolve", {}).items():
        if v.get(attr):
            hit = [i["values"] for i in prior if i["type"] == r["type"] and i["values"].get(r["match"]) == v[attr]]
            if len(hit) == 1:
                v.setdefault(r["as"], hit[0].get(r["use"]))
    return v


def identity(rule: Json, values: Json) -> str:
    return json.dumps([first(values, expr) for expr in rule["identity"]])


def import_id(rule: Json, new: Json, old: Json) -> str | None:
    def sub(m: re.Match[str]) -> str:
        src, expr = (old, m[1][4:]) if m[1].startswith("old.") else (new, m[1])
        value = first(src, expr)[1]
        if value == "":
            raise KeyError(expr)
        return str(value)

    for template in rule.get("import_id", []):
        try:
            iid = re.sub(r"\{([^}]+)\}", sub, template)
        except KeyError:
            continue
        reject = rule.get("import_id_reject")
        return None if reject and re.search(reject, iid) else iid
    return None


def state_instances(module: Json) -> list[Json]:
    out = [r for r in module.get("resources", []) if r.get("mode") == "managed"]
    for child in module.get("child_modules", []):
        out += state_instances(child)
    return out


def resource_address(instance_address: str) -> str:
    """a.b["k"] / module.m["x"].a.b[0] -> resource address (removed blocks take those)."""
    return re.sub(r"\[[^\]]*\]$", "", instance_address)


def declared(module: Json, prefix: str = "") -> set[str]:
    """Managed resources the plan's `configuration` declares, without instance keys (module.m.a.b)."""
    out = {prefix + r["address"] for r in module.get("resources", []) if r.get("mode") == "managed"}
    for name, call in module.get("module_calls", {}).items():
        out |= declared(call.get("module", {}), f"{prefix}module.{name}.")
    return out


def config_address(address: str) -> str:
    """module.m["x"].a.b["k"] -> module.m.a.b: the address as the configuration declares it."""
    return re.sub(r'\[(?:"(?:[^"\\]|\\.)*"|\d+)\]', "", address)


def plan_moves(plan: Json, rules: Json, forget: list[Json] | None = None, forget_unmatched: bool = False) -> Moves:
    """forget_unmatched: every delete without a partner is forgotten too (removed, destroy = false)
    instead of reported - e.g. to drop the old provider; whatever the new code manages of
    those objects must then be imported (they show up as creates in the next plan)."""
    prior = state_instances(plan.get("prior_state", {}).get("values", {}).get("root_module", {}))
    deletes: list[Json] = []
    creates: dict[tuple[str, str, str], list[tuple[str, Json, Json, bool]]] = {}
    in_config = {resource_address(rc["address"]) for rc in plan.get("resource_changes", [])
                 if rc.get("mode") == "managed" and rc["change"]["actions"] != ["delete"]}
    in_declared = declared(plan.get("configuration", {}).get("root_module", {}))
    for rc in plan.get("resource_changes", []):
        if rc.get("mode") != "managed":
            continue
        actions, rule = rc["change"]["actions"], rules.get(rc["type"])
        if actions == ["delete"]:
            deletes.append(rc)
        elif rule and (actions == ["create"] or rc["change"].get("importing")):
            after = resolved(rule, rc["change"].get("after") or {}, prior)
            creates.setdefault((rc["type"], rc.get("provider_name", ""), identity(rule, after)), []).append(
                (rc["address"], after, rc["change"].get("after_unknown") or {}, actions != ["create"]))

    result = Moves()
    taken: set[str] = set()

    def unmatched(rc: Json, why: str) -> None:
        rule = forget_rule(forget or [], rc) or (f"--forget-unmatched: {why}" if forget_unmatched else None)
        if rule is None:
            result.unmatched.append(f"{rc['address']}  ({why})")
        elif resource_address(rc["address"]) in in_config or config_address(rc["address"]) in in_declared:
            result.unmatched.append(f"{rc['address']}  (matches [[forget]] {rule}, but its resource is still in the configuration - tofu state rm it)")
        else:
            result.forgotten[config_address(rc["address"])] = f"{rule} ({rc.get('provider_name', '?')})"

    for rc in deletes:
        addr, rule = rc["address"], rules.get(rc["type"])
        if rule is None:
            unmatched(rc, f"no rule for type {rc['type']} in the config")
            continue
        before = resolved(rule, rc["change"].get("before") or {}, prior)
        ident = identity(rule, before)
        provider = rc.get("provider_name", "")
        candidates = [c for c in creates.get((rc["type"], provider, ident), []) if c[0] not in taken]
        if not candidates and any(k[0] == rc["type"] and k[2] == ident and k[1] != provider for k in creates):
            unmatched(rc, f"its partner is in another provider, and a move cannot cross providers - forget it ([[forget]] provider); identity={ident}")
            continue
        if len(candidates) != 1:
            unmatched(rc, ("no matching new resource" if not candidates else f"{len(candidates)} possible targets") + f"; identity={ident}")
            continue
        new_addr, after, unknown, imported = candidates[0]
        taken.add(new_addr)
        changed = [a for a in rule.get("force_new", []) if not unknown.get(a) and (after.get(a) or None) != (before.get(a) or None)]
        if not changed:
            result.moved.append((addr, new_addr))
            continue
        if imported or rule.get("forget_on_change"):
            result.forgotten[config_address(addr)] = f"force-new change in {changed}: {new_addr} {'is imported by its own import block' if imported else 'is created'}"
            continue
        iid = import_id(rule, after, before)
        if iid is None:
            result.unmatched.append(f"{addr} -> {new_addr}  (force-new change in {changed}, and not importable)")
            continue
        result.imports.append((new_addr, iid, addr, changed))
        result.removed.add(config_address(addr))
    result.forgotten = {k: v for k, v in result.forgotten.items() if k not in result.removed}
    return result


def render(result: Moves) -> dict[str, str]:
    """File name -> generated region body."""
    return {
        "moved.tf": "".join(f"moved {{\n  from = {a}\n  to   = {b}\n}}\n" for a, b in result.moved) + "".join(
            f"removed {{\n  from = {r}\n  lifecycle {{\n    destroy = false\n  }}\n}}\n"
            for r in sorted(result.forgotten)
        ),
        "moved_imports.tf": "".join(
            f"import {{\n  to = {new}\n  id = {string(iid)}\n}}\n"
            for new, iid, *_ in result.imports
        ) + "".join(
            f"removed {{\n  from = {r}\n  lifecycle {{\n    destroy = false\n  }}\n}}\n"
            for r in sorted(result.removed)
        ),
    }


def replace_region(text: str, body: str) -> str:
    """Put body between the markers (appended at the end if there are none yet)."""
    if BEGIN in text:
        head, rest = text.split(BEGIN, 1)
        text = head.rstrip("\n") + "\n" + rest.split(END, 1)[1]
    text = text.rstrip("\n")
    if not body:
        return text + "\n" if text else ""
    return (text + "\n\n" if text else "") + BEGIN + body + END


def write_files(result: Moves, root: Path) -> None:
    for name, body in render(result).items():
        path = root / name
        if not body and not path.exists():
            continue
        old = path.read_text() if path.exists() else ""
        if BEGIN in old and END not in old.split(BEGIN, 1)[1]:
            sys.exit(f"{path}: '{BEGIN.strip()}' without '{END.strip()}' after it - fix the markers by hand, then run again")
        new = replace_region(old, body)
        if new != old:
            path.write_text(new)
            print(f"updated {path}")


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--rules", default=str(RULES_FILE), help="rules file (default: %(default)s)")
    p.add_argument("--env", help="environment whose root gets moved.tf / moved_imports.tf (default: main_environment of the configuration)")
    p.add_argument("--plan", help="`tofu show -json` of the plan (default: <environments_dir>/<env>/plan.json)")
    p.add_argument("--report", help="report file (default: <bootstrap_dir>/<env>/reports/moved.md)")
    p.add_argument("--forget-unmatched", action="store_true",
                   help="forget every delete without a partner (removed, destroy = false) instead of failing - e.g. to drop the old provider")
    p.add_argument("--dry-run", action="store_true", help="print the blocks instead of writing the files")


def run(args: argparse.Namespace, cfg: Config) -> None:
    env = cfg.environment_name(args.env)
    root = cfg.environment(env)
    plan_path = Path(args.plan) if args.plan else root / "plan.json"
    if not plan_path.is_file():
        sys.exit(f"no plan JSON at {plan_path} - in the root: tofu plan -out=plan.tfplan && tofu show -json plan.tfplan > plan.json (or pass --plan)")
    plan = json.loads(plan_path.read_text())
    if "resource_changes" not in plan:
        sys.exit(f"{plan_path} is not a plan (no resource_changes) - it must come from `tofu show -json plan.tfplan`, not from `tofu show -json` of the state")
    changes = [rc for rc in plan["resource_changes"] if rc.get("mode") == "managed"]
    acts = [rc["change"]["actions"] for rc in changes]
    print(f"plan {plan_path}: {len(changes)} resources, {acts.count(['delete'])} to delete, {acts.count(['create'])} to create", flush=True)
    result = plan_moves(plan, *load_rules(args.rules), forget_unmatched=args.forget_unmatched)
    summary = (f"{len(result.moved)} moved, {len(result.imports)} imported, "
               f"{len(result.removed)} old resources forgotten after import, "
               f"{len(result.forgotten)} forgotten by [[forget]] rules, {len(result.unmatched)} unmatched")
    print(summary, flush=True)
    if args.dry_run:
        for name, body in render(result).items():
            print(f"--- {name}\n{body}", end="")
    else:
        write_files(result, root)
    report = Path(args.report) if args.report else Workspace.of(cfg, env).reports / "moved.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    mode = "--forget-unmatched: every unpaired delete is forgotten" if args.forget_unmatched else "unpaired deletes are reported (exit 1)"
    report.write_text("\n".join(["# moved blocks", "", summary, "", f"Mode: {mode}", "", f"## Unmatched ({len(result.unmatched)})", "",
                                 *[f"- {u}" for u in result.unmatched], "",
                                 f"## Forgotten by [[forget]] rules ({len(result.forgotten)})", "",
                                 *[f"- {r}  ([[forget]] {why})" for r, why in sorted(result.forgotten.items())], "",
                                 f"## Moved ({len(result.moved)})", "", *[f"- {a} -> {b}" for a, b in result.moved], "",
                                 f"## Imported instead of moved ({len(result.imports)})", "",
                                 *[f"- {old} -> {new} (id {iid}; force-new: {', '.join(ch)})" for new, iid, old, ch in result.imports], ""]))
    keep_history(report)
    print(f"report: {report} (+ history/)", flush=True)
    if result.unmatched:
        print(f"\nUNMATCHED ({len(result.unmatched)}) - these would still be destroyed; handle them by hand:", flush=True)
        for line in result.unmatched:
            print(f"  {line}", flush=True)
        print(f"FAILED: {len(result.unmatched)} unmatched delete(s) - listed above and in {report}", file=sys.stderr)
        sys.exit(1)
    print("OK: nothing unmatched")


COMMAND = Command("moved", "moved / import + removed blocks for resources whose address changed, from your plan JSON", arguments, run, __doc__)
