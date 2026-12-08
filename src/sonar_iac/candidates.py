"""List what could be deleted: quality gates and profiles no project uses (from the data files), and with
--usage (SonarQube's project list) stale projects and projects without a file.

Rules (a suggestion; a human decides):
  gate     unused: no project's quality_gate (var.gates.<module>.name, its own or its team's local.team)
           names it, not is_default (projects without a gate use the default)
           duplicate: same conditions as another gate -> merge_into (default, most used, first slug)
  profile  unused: no project's resolved quality_profiles, not is_default, no profile has it as parent
  project  never_analyzed / stale (no analysis for stale_after_days) / empty (0 lines of code);
           unmanaged: in SonarQube, no project file (then gate / profile usage is incomplete)

--usage: a JSON list of {key, lastAnalysisDate?, ncloc?} - api/projects/search (Administer System: it lists
every project, a Browse-only token only the ones it can browse) joined with api/measures/search ncloc.

Gates and profiles are named by their module name (data/quality_gates/<module>.tf …). Usage is only complete if every
SonarQube project has a file and names gates and profiles by reference. A name with '/' is never a candidate (see SLASH).
A module with `cleanup_exempt = "<reason> until <YYYY-MM-DD>"` is listed as exempt until that date, then again as a candidate.

  mise run cleanup:candidates
"""

import argparse
import json
import re
import sys
from collections.abc import Mapping, Sequence
from datetime import date, datetime
from pathlib import Path

from sonar_iac.command import Command
from sonar_iac.common import Json, keep_history
from sonar_iac.hcl import Ref, blocks, literal
from sonar_iac.projects import all_projects, resolved, team_values

CONFIG: Json = {
    "data_dir": "data",
    "environments_dir": "environments",
    "out": ".reports/candidates.json",
    "usage": None,
    "stale_after_days": 180,
}


class CandidatesError(Exception):
    pass


EXEMPT = re.compile(r"(\S.*) until (\d{4}-\d{2}-\d{2})")


def split_exempt(candidates: list[Json], today: date) -> tuple[list[Json], list[Json]]:
    """(candidates, exempt): an exemption holds through its date; after it, its reason goes into the evidence."""
    keep, exempt = [], []
    for c in candidates:
        if not (text := c.pop("cleanup_exempt", None)):
            keep.append(c)
            continue
        m = EXEMPT.fullmatch(str(text))
        try:
            until = date.fromisoformat(m[2]) if m else None
        except ValueError:
            until = None
        if m is None or until is None:
            raise CandidatesError(f"{c['file']}: cleanup_exempt must be '<reason> until <YYYY-MM-DD>', got {text!r}")
        if today <= until:
            exempt.append(c | {"reason": m[1], "until": m[2]})
        else:
            keep.append(c | {"evidence": f"{c['evidence']}; exemption expired {m[2]}: {m[1]}"})
    return keep, exempt


def gate_actions(
    conditions: Mapping[str, Sequence[tuple[str, ...]]], default: Mapping[str, bool], builtin: Mapping[str, bool], users: Mapping[str, int]
) -> dict[str, tuple[str, str]]:
    """gate => (keep | delete | merge, merge_into). Shared with the bootstrap's cleanup report."""

    def rank(n: str) -> tuple[bool, bool, int, str]:
        return not builtin.get(n), not default.get(n), -users.get(n, 0), n

    out = {}
    for g, conds in conditions.items():
        target = min((n for n in conditions if sorted(conditions[n]) == sorted(conds)), key=rank)
        if builtin.get(g) or default.get(g):
            out[g] = ("keep", "")
        elif not users.get(g):
            out[g] = ("delete", "")
        else:
            out[g] = ("merge", target) if target != g else ("keep", "")
    return out


def profile_deletable(default: bool, builtin: bool, users: int, is_parent: bool) -> bool:
    """Deleting a parent deletes its children. Shared with the bootstrap's cleanup report."""
    return not (default or builtin or users or is_parent)


def project_rule(last_analysis: str | None, ncloc: str | None, now: datetime, days: int) -> tuple[str, str]:
    """(rule, evidence), ("", "") = keep. last_analysis as SonarQube gives it (2026-01-31T12:00:00+0000)."""
    if not last_analysis:
        return "never_analyzed", "never analyzed"
    age = (now - datetime.strptime(last_analysis, "%Y-%m-%dT%H:%M:%S%z")).days
    if age > days:
        return "stale", f"last analysis {last_analysis[:10]} ({age} days ago)"
    if ncloc == "0":
        return "empty", "0 lines of code"
    return "", ""


def find_projects(projects: dict[str, Json], usage: list[Json], now: datetime, days: int) -> list[Json]:
    out = []
    for u in sorted(usage, key=lambda u: u["key"]):
        p = projects.get(u["key"])
        rule, evidence = project_rule(u.get("lastAnalysisDate"), u.get("ncloc"), now, days) if p else ("unmanaged", "in SonarQube, no project file")
        if rule:
            out.append(
                {
                    "id": f"project:{u['key']}",
                    "kind": "project",
                    "name": u.get("name", ""),
                    "rule": rule,
                    "evidence": evidence,
                    "file": p["file"] if p else "",
                    "folder": p["folder"] if p else "",
                    "merge_into": "",
                    "cleanup_exempt": p.get("cleanup_exempt") if p else None,
                }
            )
    return out


def project_dirs(data_dir: Path, environments_dir: Path) -> list[Path]:
    """data/projects and every environment's extra project folder."""
    # shortcut: extra_projects_dirs assumed at environments/<env>/projects (the README's example), read the HCL if others appear
    return [data_dir / "projects", *sorted(d for d in environments_dir.glob("*/projects") if d.is_dir())]


def named(value: object, folder: str) -> str | None:
    """The module a reference var.<folder>.<module>.name names; None for anything else."""
    m = re.fullmatch(rf"var\.{folder}\.(\w+)\.name", value) if isinstance(value, Ref) else None
    return m[1] if m else None


def load_projects(projects_dirs: list[Path]) -> dict[str, Json]:
    """key => {file, folder, quality_gate, quality_profiles (language => module), cleanup_exempt}, local.team taken in."""
    out = {}
    for d in projects_dirs:
        try:
            projects = all_projects(d)
            for p in projects:
                a = resolved(p.attrs, team_values(p.path.parent))
                out[p.key] = {
                    "file": str(p.path),
                    "folder": p.team,
                    "quality_gate": named(a.get("quality_gate"), "gates"),
                    "quality_profiles": {lang: m for lang, v in (a.get("quality_profiles") or {}).items() if (m := named(v, "profiles"))},
                    "cleanup_exempt": a.get("cleanup_exempt"),
                }
        except ValueError as e:
            raise CandidatesError(str(e)) from None
    return out


def objects(folder: Path) -> dict[str, tuple[Path, Json]]:
    """Module name => (its file, its literal attributes; a reference as its "${…}" text)."""
    out = {}
    for f in sorted(folder.glob("*.tf")):
        for name, attrs in blocks(f, "module"):
            out[name] = (f, {k: (v if isinstance(v, str) and v.startswith("${") else literal(v, f"{f}: {k}")) for k, v in attrs.items()})
    return out


def find(data_dir: Path, projects: dict[str, Json]) -> list[Json]:
    gates = objects(data_dir / "quality_gates")
    profiles = objects(data_dir / "quality_profiles")
    default_gate = next((g for g, (_, v) in gates.items() if v.get("is_default")), None)
    gate_users: dict[str, int] = {}
    profile_users: dict[str, int] = {}
    for p in projects.values():
        if gate := p.get("quality_gate") or default_gate:
            gate_users[gate] = gate_users.get(gate, 0) + 1
        for m in p.get("quality_profiles", {}).values():
            profile_users[m] = profile_users.get(m, 0) + 1

    out = []
    actions = gate_actions(
        {g: [(c["metric"], c["op"], str(c["threshold"])) for c in v.get("conditions", [])] for g, (_, v) in gates.items()},
        {g: bool(v.get("is_default")) for g, (_, v) in gates.items()},
        {},
        gate_users,
    )
    for g, (action, target) in actions.items():
        f, v = gates[g]
        if action == "keep" or "/" in v["name"]:  # the provider splits association IDs on "/": its use is unknown
            continue
        rule = "unused" if action == "delete" else "duplicate"
        evidence = "no project uses it" if rule == "unused" else f"same conditions as {target} ({gate_users[g]} projects)"
        out.append({"id": f"gate:{g}", "kind": "gate", "name": v["name"], "rule": rule, "evidence": evidence,
                    "file": str(f), "folder": "", "merge_into": target, "cleanup_exempt": v.get("cleanup_exempt")})
    # a parent is a managed profile (module.<x>.name) or a profile's name
    parents = {m[1] if (m := re.fullmatch(r"\$\{module\.(\w+)\.name\}", str(v.get("parent")))) else (v.get("language"), v.get("parent"))
               for _, v in profiles.values()}
    for pid, (f, v) in profiles.items():
        if "/" not in v["name"] and profile_deletable(
            bool(v.get("is_default")), False, profile_users.get(pid, 0), pid in parents or (v.get("language"), v.get("name")) in parents
        ):
            out.append({"id": f"profile:{pid}", "kind": "profile", "name": v["name"], "rule": "unused",
                        "evidence": "no project uses it, not a parent", "file": str(f), "folder": "", "merge_into": "",
                        "cleanup_exempt": v.get("cleanup_exempt")})
    return out


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--data-dir", default=CONFIG["data_dir"])
    p.add_argument("--environments-dir", default=CONFIG["environments_dir"], help="extra <env>/projects/")
    p.add_argument("--out", default=CONFIG["out"], help="(default: %(default)s)")
    p.add_argument("--usage", default=CONFIG["usage"], help="SonarQube project list (JSON, see above); without it: gates / profiles only")
    p.add_argument("--stale-after-days", type=int, default=CONFIG["stale_after_days"], help="(default: %(default)s)")


def run(args: argparse.Namespace) -> None:
    envs = Path(args.environments_dir)
    try:
        projects = load_projects(project_dirs(Path(args.data_dir), envs))
        found = find(Path(args.data_dir), projects)
        if args.usage:
            found += find_projects(projects, json.loads(Path(args.usage).read_text()), datetime.now().astimezone(), args.stale_after_days)
        candidates, exempt = split_exempt(found, date.today())
    except CandidatesError as e:
        sys.exit(str(e))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"candidates": candidates, "exempt": exempt}, indent=2) + "\n")
    keep_history(out)
    for c in candidates:
        print(f"{c['id']}: {c['rule']} - {c['evidence']}")
    print(f"{len(candidates)} candidates, {len(exempt)} exempt -> {out}")
    if not args.usage:
        print("no --usage: projects not checked, and gate / profile usage assumes every SonarQube project has a file")
    elif any(c["rule"] == "unmanaged" for c in candidates):
        print("unmanaged projects: their gates / profiles are not counted - give them a file (or delete them) first")


COMMAND = Command("candidates", "List gates / profiles no project uses and, with --usage, stale and unmanaged projects", arguments, run, __doc__)
