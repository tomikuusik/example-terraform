import csv
import tempfile
from pathlib import Path

from bootstrap.generate.cleanup import GATE_COLUMNS, PROFILE_COLUMNS, PROJECT_COLUMNS, gate_rows, profile_rows, project_rows, write_csv
from bootstrap.generate.config.context import Converter, load_settings
from tools.lib.common import Json


def main() -> None:
    proj = lambda key, **kw: {"key": key, "name": key.upper(), "tags": [], "quality_gate": {"name": "Sonar way", "default": True},  # noqa: E731
                              "quality_profiles": [{"key": "p0", "language": "java", "name": "Sonar way", "isDefault": True}],
                              "branches": [{"name": "main", "isMain": True}], "binding": None,
                              "lastAnalysisDate": "2026-11-01T10:00:00+0000"} | kw
    snap: Json = {
        "instance.json": {"fetched_at": "2026-11-18T00:00:00+00:00"},
        "quality_gates.json": [
            {"name": "Sonar way", "isBuiltIn": True, "isDefault": True, "caycStatus": "compliant", "conditions": [{"metric": "new_coverage", "op": "LT", "error": "80"}]},
            {"name": "Copy", "conditions": [{"metric": "new_coverage", "op": "LT", "error": "80"}]},
            {"name": "Strict", "conditions": [{"metric": "coverage", "op": "LT", "error": "90"}]},
            {"name": "Copy2", "conditions": [{"metric": "new_coverage", "op": "LT", "error": "80"}]},
        ],
        "quality_profiles.json": [
            {"key": "p0", "name": "Sonar way", "language": "java", "isBuiltIn": True, "isDefault": True, "activeRuleCount": 500},
            {"key": "p1", "name": "My Java", "language": "java", "parentName": "Sonar way", "activeRuleCount": 510,
             "activeDeprecatedRuleCount": 2, "rulesUpdatedAt": "2026-10-01T00:00:00+0000", "parentKey": "p0"},
            {"key": "p2", "name": "Parent", "language": "java"},
            {"key": "p3", "name": "Child", "language": "java", "parentKey": "p2"},
        ],
        "measures.json": [{"component": k, "metric": "ncloc", "value": v} for k, v in
                          (("org:old", "0"), ("org:nosvc", "50"), ("org:lost", "10"), ("FOO:dup", "5"), ("org:move", "100"))]
                         + [{"component": "org:lost", "metric": "violations", "value": "3"}],
        "applications.json": [{"key": "app", "projects": [{"key": "org:one"}]}],
        "portfolios.json": [{"key": "pf", "selectedProjects": [{"projectKey": "org:one"}]}],
        "projects.json": [
            proj("org:one", quality_gate={"name": "Strict", "default": False}, tags=["x"],
                 quality_profiles=[{"key": "p1", "language": "java", "name": "My Java", "isDefault": False}],
                 binding={"alm": "github", "key": "gh", "repository": "org/one"}),
            proj("org:old", lastAnalysisDate="2025-01-01T00:00:00+0000"),
            proj("org:never", lastAnalysisDate=None, branches=[]),
            proj("org:nosvc"),
            proj("org:lost", quality_gate={"name": "Copy2", "default": False}),
            proj("FOO:dup"),
            proj("org:move", lastAnalysisDate="2025-06-01T00:00:00+0000"),
        ],
    }
    props = {"org:one": {"sof_code": "S1", "service_id": "42", "repo": "org:one"}, "org:old": {"service_id": "42"},
             "org:nosvc": {"repo": "org:nosvc"}, "org:move": {"repo": "Org:Move", "service_id": "7"}, "FOO:dup": {"conflict": "matches 2 repositories: a:dup, b:dup"}}
    c = Converter(snap, load_settings(None), props)

    repos = {"org/nosvc": {"archived": True, "pushed_at": "2024-01-01T00:00:00Z"}, "org/move": {"archived": False, "pushed_at": "2026-11-01T00:00:00Z"}}
    rows = {r["key"]: r for r in project_rows(c, repos)}
    assert set(PROJECT_COLUMNS) == set(rows["org:one"]), rows["org:one"]
    assert (rows["org:one"]["folder"], rows["org:one"]["reason"]) == ("s42", ""), rows["org:one"]
    assert rows["org:one"]["in_views"] == "app pf" and rows["org:one"]["binding"] == "org/one"
    assert (rows["org:one"]["quality_gate"], rows["org:one"]["quality_profiles"], rows["org:one"]["days_since"]) == ("Strict", "java: My Java", 16)
    assert (rows["org:old"]["folder"], rows["org:old"]["reason"]) == ("_cleanup", "last analysis 2025-01-01 (686 days before the fetch)"), rows["org:old"]
    assert (rows["org:never"]["reason"], rows["org:never"]["days_since"], rows["org:never"]["branches"]) == ("never analyzed", "", 0)
    assert (rows["org:nosvc"]["folder"], rows["org:nosvc"]["reason"], rows["org:nosvc"]["matched_repo"]) == ("_unowned", "GitHub repository has no service_id", "org:nosvc")
    assert rows["org:lost"]["reason"] == "no matching GitHub repository (reports/match.md)"
    assert (rows["FOO:dup"]["folder"], rows["FOO:dup"]["conflict"]) == ("_conflict", "matches 2 repositories: a:dup, b:dup")
    assert rows["FOO:dup"]["quality_gate"] == "Sonar way (default)" and rows["FOO:dup"]["quality_profiles"] == "", "defaults are not listed"
    # SQ-24: lines of code, repository activity, suggestions
    assert (rows["org:lost"]["ncloc"], rows["org:lost"]["issues"], rows["org:never"]["ncloc"]) == ("10", "3", "")
    assert (rows["org:nosvc"]["repo_archived"], rows["org:nosvc"]["repo_pushed_at"], rows["org:lost"]["repo_archived"]) == (True, "2024-01-01T00:00:00Z", "")
    suggested = {k: (r["suggested_action"], r["suggested_team"]) for k, r in rows.items()}
    assert suggested == {"org:one": ("keep", ""),  # service folder
                         "org:old": ("delete", ""), "org:never": ("delete", ""),  # 0 LOC / never analyzed
                         "org:nosvc": ("delete", ""),  # repository archived
                         "org:move": ("move", "s7"),  # one repository with a service_id
                         "org:lost": ("decide", ""), "FOO:dup": ("decide", "")}, suggested
    no_list = {r["key"]: r for r in project_rows(c)}  # custom properties only: no repository list
    assert (no_list["org:nosvc"]["repo_archived"], no_list["org:nosvc"]["suggested_action"], no_list["org:move"]["suggested_action"]) == ("", "decide", "move")

    gates = {r["name"]: r for r in gate_rows(snap)}
    assert set(GATE_COLUMNS) == set(gates["Copy"])
    assert (gates["Copy"]["same_as"], gates["Sonar way"]["same_as"], gates["Strict"]["same_as"]) == ("Copy2", "Copy", ""), gates
    assert (gates["Sonar way"]["projects"], gates["Strict"]["project_keys"], gates["Copy"]["projects"]) == (5, "org:one", 0)
    assert {n: (g["suggested_action"], g["merge_into"]) for n, g in gates.items()} == {
        "Sonar way": ("keep", ""), "Strict": ("keep", ""), "Copy": ("delete", ""), "Copy2": ("merge", "Sonar way")}, gates
    assert gates["Sonar way"]["default"] and gates["Sonar way"]["builtin"] and gates["Strict"]["conditions"] == "coverage LT 90"

    profiles = {r["name"]: r for r in profile_rows(snap)}
    assert set(PROFILE_COLUMNS) == set(profiles["My Java"])
    assert profiles["My Java"] == {"language": "java", "name": "My Java", "parent": "Sonar way", "default": False, "builtin": False,
                                   "projects": 1, "active_rules": 510, "deprecated_rules": 2, "rules_updated": "2026-10-01",
                                   "suggested_action": "keep"}, profiles["My Java"]
    assert profiles["Sonar way"]["projects"] == 6
    assert (profiles["Parent"]["suggested_action"], profiles["Child"]["suggested_action"]) == ("keep", "delete"), "a parent is never deleted"

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp, "projects.csv")
        write_csv(path, PROJECT_COLUMNS, list(rows.values()))
        assert path.read_bytes().startswith(b"\xef\xbb\xbf"), "BOM for Excel"
        with path.open(encoding="utf-8-sig") as f:
            assert next(csv.reader(f)) == PROJECT_COLUMNS


if __name__ == "__main__":
    main()
