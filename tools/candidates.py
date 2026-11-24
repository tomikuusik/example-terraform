"""List what could be deleted: quality gates and profiles no project uses (from the data files), and with
--usage (SonarQube's project list) stale projects and projects without a file.

Rules (a suggestion; a human decides):
  gate     unused: no project's resolved quality_gate (folder _defaults.yml -> project file, plus any
           environment's project_overrides), not is_default (projects without a gate use the default)
           duplicate: same conditions as another gate -> merge_into (default, most used, first slug)
  profile  unused: no project's resolved quality_profiles, not is_default, no profile has it as parent
  project  never_analyzed / stale (no analysis for stale_after_days) / empty (0 lines of code);
           unmanaged: in SonarQube, no project file (then gate / profile usage is incomplete)

--usage: a JSON list of {key, lastAnalysisDate?, ncloc?} - api/projects/search (Administer System: it lists
every project, a Browse-only token only the ones it can browse) joined with api/measures/search ncloc.

Usage is only complete if every SonarQube project has a file. A name with '/' is never a candidate (see SLASH).
A file with `cleanup_exempt: "<reason> until <YYYY-MM-DD>"` is listed as exempt until that date, then again as a candidate.

  mise run cleanup:candidates
"""

import argparse
import json
import re
import sys
from collections.abc import Mapping, Sequence
from datetime import date, datetime
from pathlib import Path

import hcl2

from tools.lib.common import Json, keep_history, load_yaml
from tools.lib.platform import OPTIONS, literal
from tools.lib.projects import folder_defaults, last_set, project_files

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG: Json = {
    "data_dir": "data",  # quality_gates/, quality_profiles/, projects/
    "environments_dir": "environments",
    "out": ".reports/candidates.json",
    "usage": None,  # optional, see the docstring
    "stale_after_days": 180,
}


class CandidatesError(Exception):
    pass


# SLASH: the provider splits association IDs on '/', so a gate / profile named with one has no project
# association in the files: its use is unknown and it is never a candidate (rename it in SonarQube first).
EXEMPT = re.compile(r"(\S.*) until (\d{4}-\d{2}-\d{2})")  # same as the schemas' pattern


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

    # The one a group of identical gates merges into: built-in, default, most used, first by name.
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


def load_projects(projects_dirs: list[Path]) -> dict[str, Json]:
    """key => {file, folder, quality_gate, quality_profiles, cleanup_exempt}, the folders' _defaults.yml
    under the project file. projects_dirs[0] is data/projects; an environment's tree also inherits from it."""
    out = {}
    for d in projects_dirs:
        roots = list(dict.fromkeys([projects_dirs[0], d]))
        for f in project_files(d):
            folder = f.parent.relative_to(d)
            p = load_yaml(f)
            layers = [*folder_defaults(roots, folder), p]
            out[p["key"]] = {
                "file": str(f),
                "folder": folder.as_posix(),
                "quality_gate": last_set(layers, "quality_gate"),
                "quality_profiles": {lang: slug for layer in layers for lang, slug in (layer.get("quality_profiles") or {}).items()},
                "cleanup_exempt": p.get("cleanup_exempt"),  # the project file's own, never a folder's
            }
    return out


def load_overrides(environments_dir: Path) -> list[Json]:
    """Every environment's project_overrides values (of any module block, literal HCL only)."""
    out = []
    for f in sorted(environments_dir.glob("*/main.tf")):
        with f.open() as fh:
            modules = hcl2.load(fh, serialization_options=OPTIONS).get("module", [])
        for block in modules:
            for name, body in block.items():
                try:
                    out += literal(body.get("project_overrides", {}), f"{f}: module.{name}.project_overrides").values()
                except ValueError as e:
                    raise CandidatesError(str(e)) from None
    return out


def find(data_dir: Path, projects: dict[str, Json], overrides: list[Json]) -> list[Json]:
    gates = {f.stem: load_yaml(f) for f in sorted((data_dir / "quality_gates").glob("*.yaml"))}
    profiles = {f"{f.parent.name}/{f.stem}": load_yaml(f) for f in sorted((data_dir / "quality_profiles").glob("*/*.yaml"))}
    default_gate = next((g for g, v in gates.items() if v.get("is_default")), None)
    gate_users: dict[str, int] = {}
    profile_users: dict[str, int] = {}
    for p in [*projects.values(), *overrides]:
        if gate := p.get("quality_gate") or (default_gate if "file" in p else None):  # an override without a gate adds none
            gate_users[gate] = gate_users.get(gate, 0) + 1
        for lang, slug in p.get("quality_profiles", {}).items():
            profile_users[f"{lang}/{slug}"] = profile_users.get(f"{lang}/{slug}", 0) + 1

    out = []
    actions = gate_actions(
        {g: [(c["metric"], c["op"], str(c["threshold"])) for c in v.get("conditions", [])] for g, v in gates.items()},
        {g: bool(v.get("is_default")) for g, v in gates.items()},
        {},
        gate_users,
    )
    for g, (action, target) in actions.items():
        if action == "keep" or "/" in gates[g]["name"]:  # see SLASH
            continue
        rule = "unused" if action == "delete" else "duplicate"
        evidence = "no project uses it" if rule == "unused" else f"same conditions as {target} ({gate_users[g]} projects)"
        out.append(
            {
                "id": f"gate:{g}",
                "kind": "gate",
                "name": gates[g]["name"],
                "rule": rule,
                "evidence": evidence,
                "file": str(data_dir / "quality_gates" / f"{g}.yaml"),
                "folder": "",
                "merge_into": target,
                "cleanup_exempt": gates[g].get("cleanup_exempt"),
            }
        )
    parents = {(v.get("language"), v.get("parent")) for v in profiles.values()}
    for pid, v in profiles.items():
        if "/" not in v["name"] and profile_deletable(
            bool(v.get("is_default")), False, profile_users.get(pid, 0), (v.get("language"), v.get("name")) in parents
        ):
            out.append(
                {
                    "id": f"profile:{pid}",
                    "kind": "profile",
                    "name": v["name"],
                    "rule": "unused",
                    "evidence": "no project uses it, not a parent",
                    "file": str(data_dir / "quality_profiles" / f"{pid}.yaml"),
                    "folder": "",
                    "merge_into": "",
                    "cleanup_exempt": v.get("cleanup_exempt"),
                }
            )
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data-dir", default=CONFIG["data_dir"])
    p.add_argument("--environments-dir", default=CONFIG["environments_dir"], help="project_overrides, extra <env>/projects/")
    p.add_argument("--out", default=CONFIG["out"], help="(default: %(default)s)")
    p.add_argument("--usage", default=CONFIG["usage"], help="SonarQube project list (JSON, see above); without it: gates / profiles only")
    p.add_argument("--stale-after-days", type=int, default=CONFIG["stale_after_days"], help="(default: %(default)s)")
    args = p.parse_args()
    envs = Path(args.environments_dir)
    # shortcut: extra_projects_dirs assumed at environments/<env>/projects (the README's example), read the HCL if others appear
    dirs = [Path(args.data_dir) / "projects", *sorted(d for d in envs.glob("*/projects") if d.is_dir())]
    try:
        projects = load_projects(dirs)
        found = find(Path(args.data_dir), projects, load_overrides(envs))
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


if __name__ == "__main__":
    main()
