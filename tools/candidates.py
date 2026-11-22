"""List what could be deleted: quality gates and profiles no project uses (from the data files).

Rules (a suggestion; a human decides):
  gate     unused: no project's resolved quality_gate (_team.yml -> project file, plus any
           environment's project_overrides), not is_default (projects without a gate use the default)
           duplicate: same conditions as another gate -> merge_into (default, most used, first slug)
  profile  unused: no project's resolved quality_profiles, not is_default, no profile has it as parent

Usage is only complete if every SonarQube project has a file.
A file with `cleanup_exempt: "<reason> until <YYYY-MM-DD>"` is listed as exempt until that date, then again as a candidate.

  mise run cleanup:candidates
"""

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

import hcl2

from tools.lib.common import Json, keep_history, load_yaml
from tools.lib.platform import OPTIONS, literal

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG: Json = {
    "config_dir": "config",
    "projects_dir": "projects",
    "environments_dir": "environments",
    "out": ".reports/candidates.json",
}


class CandidatesError(Exception):
    pass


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
    conditions: dict[str, list[tuple[str, ...]]], default: dict[str, bool], builtin: dict[str, bool], users: dict[str, int]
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


def load_projects(projects_dirs: list[Path]) -> dict[str, Json]:
    """key => {file, folder, quality_gate, quality_profiles, cleanup_exempt}, _team.yml under the project file."""
    out = {}
    for d in projects_dirs:
        for f in sorted(d.glob("*/*.yaml")):
            p, team = load_yaml(f), load_yaml(f.parent / "_team.yml") if (f.parent / "_team.yml").exists() else {}
            out[p["key"]] = {
                "file": str(f),
                "folder": f.parent.name,
                "quality_gate": p.get("quality_gate", team.get("quality_gate")),
                "quality_profiles": team.get("quality_profiles", {}) | p.get("quality_profiles", {}),
                "cleanup_exempt": p.get("cleanup_exempt"),  # the project file's own, never _team.yml's
            }
    return out


def load_overrides(environments_dir: Path) -> list[Json]:
    """Every environment's module "stack" project_overrides values (literal HCL only)."""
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


def find(config_dir: Path, projects: dict[str, Json], overrides: list[Json]) -> list[Json]:
    gates = {f.stem: load_yaml(f) for f in sorted((config_dir / "quality_gates").glob("*.yaml"))}
    profiles = {f"{f.parent.name}/{f.stem}": load_yaml(f) for f in sorted((config_dir / "quality_profiles").glob("*/*.yaml"))}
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
        if action == "keep":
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
                "file": str(config_dir / "quality_gates" / f"{g}.yaml"),
                "folder": "",
                "merge_into": target,
                "cleanup_exempt": gates[g].get("cleanup_exempt"),
            }
        )
    parents = {(v.get("language"), v.get("parent")) for v in profiles.values()}
    for pid, v in profiles.items():
        if profile_deletable(bool(v.get("is_default")), False, profile_users.get(pid, 0), (v.get("language"), v.get("name")) in parents):
            out.append(
                {
                    "id": f"profile:{pid}",
                    "kind": "profile",
                    "name": v["name"],
                    "rule": "unused",
                    "evidence": "no project uses it, not a parent",
                    "file": str(config_dir / "quality_profiles" / f"{pid}.yaml"),
                    "folder": "",
                    "merge_into": "",
                    "cleanup_exempt": v.get("cleanup_exempt"),
                }
            )
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config-dir", default=CONFIG["config_dir"])
    p.add_argument("--projects-dir", default=CONFIG["projects_dir"])
    p.add_argument("--environments-dir", default=CONFIG["environments_dir"], help="project_overrides, extra <env>/projects/")
    p.add_argument("--out", default=CONFIG["out"], help="(default: %(default)s)")
    args = p.parse_args()
    envs = Path(args.environments_dir)
    # shortcut: extra_projects_dirs assumed at environments/<env>/projects (the README's example), read the HCL if others appear
    dirs = [Path(args.projects_dir), *sorted(d for d in envs.glob("*/projects") if d.is_dir())]
    try:
        candidates, exempt = split_exempt(find(Path(args.config_dir), load_projects(dirs), load_overrides(envs)), date.today())
    except CandidatesError as e:
        sys.exit(str(e))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"candidates": candidates, "exempt": exempt}, indent=2) + "\n")
    keep_history(out)
    for c in candidates:
        print(f"{c['id']}: {c['rule']} - {c['evidence']}")
    print(f"{len(candidates)} candidates, {len(exempt)} exempt -> {out}")


if __name__ == "__main__":
    main()
