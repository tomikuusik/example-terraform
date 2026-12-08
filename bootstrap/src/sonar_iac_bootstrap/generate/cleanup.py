"""Cleanup CSVs: one sortable table each of the projects, quality gates and quality profiles, to
decide what to delete or move (sonar-iac cleanup then applies a decisions CSV). Offline, from the
raw SonarQube data, the GitHub match and repository list; the folder rule is generate's.

Suggestions (a check, not a decision; in projects.csv the action / team columns sonar-iac cleanup reads,
so a reviewed file is applied as is - `decide` rows are refused until changed):
  project in _cleanup / _conflict / _unowned: no lines of code (never analyzed, or ncloc 0) or its
    repository archived -> delete; one matched repository with a service_id -> move s<id>; else decide.
    A project in a service folder -> keep.
  gate: unused -> delete; same conditions as another -> merge (merge_into: the built-in, default or
    most used of them); else keep. Profile: unused and no profile inherits from it -> delete; else keep.
    (The gate / profile rules are those of sonar-iac candidates, the day-to-day cleanup:candidates.)

  uv run sonar-iac-bootstrap generate-cleanup
"""

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path

from sonar_iac.candidates import gate_actions, profile_deletable
from sonar_iac.command import Command
from sonar_iac.common import Json, keep_history
from sonar_iac.config import Config
from sonar_iac_bootstrap.generate.config.placement import Placement, clean_folder
from sonar_iac_bootstrap.lib.snapshot import Snapshot
from sonar_iac_bootstrap.settings import settings_for
from sonar_iac_bootstrap.workspace import Workspace

PROJECT_COLUMNS = ["key", "name", "folder", "reason", "last_analysis", "days_since", "branches", "quality_gate",
                   "quality_profiles", "tags", "in_views", "sof_code", "service_id", "matched_repo", "conflict", "binding",
                   "ncloc", "issues", "repo_archived", "repo_pushed_at", "action", "team"]
GATE_COLUMNS = ["name", "default", "builtin", "projects", "project_keys", "conditions", "cayc", "same_as", "suggested_action", "merge_into"]
PROFILE_COLUMNS = ["language", "name", "parent", "default", "builtin", "projects", "active_rules", "deprecated_rules", "rules_updated",
                   "suggested_action"]
CELL_MAX = 32_000  # Excel cuts a cell at 32,767 characters


def keys_cell(keys: list[str]) -> str:
    text = " ".join(sorted(keys))
    return text if len(text) <= CELL_MAX else text[:CELL_MAX].rsplit(" ", 1)[0] + " ..."


def suggest(folder: str, analyzed: bool, ncloc: str, archived: bool | None, props: Json) -> tuple[str, str]:
    if not folder.startswith("_"):
        return "keep", ""
    if not analyzed or ncloc == "0" or archived:
        return "delete", ""
    if props.get("service_id") and not props.get("conflict"):
        return "move", clean_folder("s" + props["service_id"])
    return "decide", ""


def project_rows(snap: Snapshot, placement: Placement, repos: dict[str, Json] | None = None) -> list[Json]:
    """One row per project, in the folder the placement gives it. repos: "org/name" (lower case) => GitHub repository;
    None = no list fetched."""
    measures: dict[str, Json] = {}
    for m in snap.get("measures.json", []):
        measures.setdefault(m["component"], {})[m["metric"]] = m.get("value", "")
    views: dict[str, list[str]] = {}
    for a in snap.get("applications.json", []):
        for p in a.get("projects", []):
            views.setdefault(p["key"], []).append(a["key"])
    for v in snap.get("portfolios.json", []):
        for p in v.get("selectedProjects") or []:
            views.setdefault(p.get("projectKey", p.get("key")), []).append(v["key"])
    rows = []
    for p in sorted(snap["projects.json"], key=lambda x: x["key"]):
        folder, reason = placement.of(p)
        props, last = placement.properties.get(p["key"], {}), p.get("lastAnalysisDate")
        ms = measures.get(p["key"], {})
        repo = (repos or {}).get(props.get("repo", "").replace(":", "/", 1).lower())
        archived = repo.get("archived") if repo else None
        action, team = suggest(folder, last is not None, ms.get("ncloc", ""), archived, props)
        rows.append({
            "key": p["key"], "name": p["name"], "folder": folder, "reason": reason,
            "last_analysis": (last or "")[:10],
            "days_since": (snap.now - datetime.strptime(last, "%Y-%m-%dT%H:%M:%S%z")).days if last else "",
            "branches": len(p.get("branches", [])),
            "quality_gate": p["quality_gate"]["name"] + (" (default)" if p["quality_gate"].get("default") else ""),
            "quality_profiles": "; ".join(f"{x['language']}: {x['name']}" for x in p["quality_profiles"] if not x["isDefault"]),
            "tags": " ".join(p.get("tags", [])), "in_views": " ".join(sorted(views.get(p["key"], []))),
            "sof_code": props.get("sof_code", ""), "service_id": props.get("service_id", ""),
            "matched_repo": props.get("repo", ""), "conflict": props.get("conflict", ""),
            "binding": (p.get("binding") or {}).get("repository", ""),
            "ncloc": ms.get("ncloc", ""), "issues": ms.get("violations", ""),
            "repo_archived": "" if archived is None else archived, "repo_pushed_at": (repo or {}).get("pushed_at", ""),
            "action": action, "team": team,
        })
    return rows


def gate_rows(snap: Json) -> list[Json]:
    users: dict[str, list[str]] = {}
    for p in snap["projects.json"]:
        users.setdefault(p["quality_gate"]["name"], []).append(p["key"])
    conditions = {g["name"]: sorted((x["metric"], x["op"], x["error"]) for x in g["conditions"]) for g in snap["quality_gates.json"]}
    gates = snap["quality_gates.json"]
    actions = gate_actions(conditions, {g["name"]: bool(g.get("isDefault")) for g in gates},
                           {g["name"]: bool(g.get("isBuiltIn")) for g in gates}, {n: len(k) for n, k in users.items()})
    rows = []
    for g in sorted(gates, key=lambda g: g["name"]):
        keys = users.get(g["name"], [])
        same = next((n for n in sorted(conditions) if n != g["name"] and conditions[n] == conditions[g["name"]]), "")
        action, target = actions[g["name"]]
        rows.append({
            "name": g["name"], "default": bool(g.get("isDefault")), "builtin": bool(g.get("isBuiltIn")),
            "projects": len(keys), "project_keys": keys_cell(keys),
            "conditions": "; ".join(" ".join(x) for x in conditions[g["name"]]),
            "cayc": g.get("caycStatus", ""), "same_as": same,
            "suggested_action": action, "merge_into": target,
        })
    return rows


def profile_rows(snap: Json) -> list[Json]:
    counts: dict[str, int] = {}
    for p in snap["projects.json"]:
        for x in p["quality_profiles"]:
            counts[x["key"]] = counts.get(x["key"], 0) + 1
    parents = {q.get("parentKey") for q in snap["quality_profiles.json"]}
    return [{
        "language": q["language"], "name": q["name"], "parent": q.get("parentName", ""),
        "default": bool(q.get("isDefault")), "builtin": bool(q.get("isBuiltIn")), "projects": counts.get(q["key"], 0),
        "active_rules": q.get("activeRuleCount", 0), "deprecated_rules": q.get("activeDeprecatedRuleCount", 0),
        "rules_updated": (q.get("rulesUpdatedAt") or "")[:10],
        "suggested_action": "delete" if profile_deletable(bool(q.get("isDefault")), bool(q.get("isBuiltIn")), counts.get(q["key"], 0), q["key"] in parents) else "keep",
    } for q in sorted(snap["quality_profiles.json"], key=lambda q: (q["language"], q["name"]))]


def write_csv(path: Path, columns: list[str], rows: list[Json]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:  # BOM: Excel opens UTF-8 correctly
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)
    keep_history(path)


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--snapshot", help="raw SonarQube data (default: <bootstrap_dir>/<main environment>/raw/sonarqube)")
    p.add_argument("--properties", help="GitHub match; skipped if missing (default: <bootstrap_dir>/<main environment>/derived/project_properties.json)")
    p.add_argument("--settings", help="bootstrap settings (default: bootstrap_settings of the configuration, bootstrap/bootstrap.yaml)")
    p.add_argument("--repos", help="GitHub repository lists; skipped if missing (default: <bootstrap_dir>/<main environment>/raw/github_repos)")
    p.add_argument("--reports", help="output folder (default: <bootstrap_dir>/<main environment>/reports)")


def run(args: argparse.Namespace, cfg: Config) -> None:
    ws = Workspace.of(cfg)
    snap = Snapshot.load(Path(args.snapshot) if args.snapshot else ws.snapshot)
    props = Path(args.properties) if args.properties else ws.project_properties
    placement = Placement(settings_for(args.settings, cfg), json.loads(props.read_text()) if props.exists() else {}, snap.now)
    repo_files = sorted((Path(args.repos) if args.repos else ws.github_repos).glob("*.json"))
    repos = {r["full_name"].lower(): r for f in repo_files for r in json.loads(f.read_text())} if repo_files else None
    out = Path(args.reports) if args.reports else ws.reports
    for name, columns, rows in (("projects.csv", PROJECT_COLUMNS, project_rows(snap, placement, repos)),
                                ("quality_gates.csv", GATE_COLUMNS, gate_rows(snap.files)),
                                ("quality_profiles.csv", PROFILE_COLUMNS, profile_rows(snap.files))):
        write_csv(out / name, columns, rows)
        print(f"{len(rows)} rows -> {out / name}")


COMMAND = Command("generate-cleanup", "Write the cleanup CSVs: projects, quality gates, quality profiles", arguments, run, __doc__)
