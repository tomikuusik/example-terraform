from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from sonar_iac.candidates import CandidatesError, find, find_projects, gate_actions, load_projects, project_dirs, project_rule, split_exempt
from sonar_iac.common import Json
from tests.helpers import at, gate, profile, project, write

NOW = datetime(2026, 7, 1, tzinfo=timezone.utc)
BASE: Json = {"id": "gate:x", "file": "x.yaml", "evidence": "no project uses it"}


def test_gate_actions() -> None:
    assert gate_actions({"a": [("m", "LT", "1")], "b": [("m", "LT", "1")], "c": []}, {}, {"b": True}, {"a": 2}) == {
        "a": ("merge", "b"),
        "b": ("keep", ""),
        "c": ("delete", ""),
    }, "built-in wins as merge target, even unused"


@pytest.fixture
def root(repo: Path) -> Path:
    config, projects, envs = repo / "data", repo / "data/projects", repo / "environments"
    for g, text in {
        "default": gate("default", "Default", default=True),
        "strict": gate("strict", "Strict", threshold="80"),
        "strict_copy": gate("strict_copy", "Strict copy", threshold="80"),
        "team": gate("team", "Team", threshold="1"),
        "extra": gate("extra", "Extra", threshold="3"),
        "unused": gate("unused", "Unused", exempt="audit until 2026-03-01"),
        "slash": gate("slash", "Gate 1/A"),
    }.items():
        write(config / f"quality_gates/{g}.tf", text)
    write(config / "quality_gates/outputs.tf", 'output "all" {\n  value = {}\n}\n')
    for m, text in {
        "java_slash": profile("java_slash", "Java/Strict"),
        "java_base": profile("java_base", "Base"),
        "java_child": profile("java_child", "Child", parent="module.java_base.name"),
        "java_builtin_child": profile("java_builtin_child", "Child2", parent='"Sonar way"'),
        "java_lone": profile("java_lone", "Lone"),
        "java_dflt": profile("java_dflt", "Dflt", default=True),
        "java_teamp": profile("java_teamp", "TeamP"),
        "py_lone": profile("py_lone", "Lone", language="py"),
    }.items():
        write(config / f"quality_profiles/{m}.tf", text)
    write(projects / "s1/_team.tf", 'locals {\n  team = {\n    quality_gate = var.gates.team.name\n    quality_profiles = { java = var.profiles.java_teamp.name }\n  }\n}\n')
    write(projects / "s1/a.tf", project("a", "local.team.quality_gate", "local.team.quality_profiles"))
    write(projects / "s2/b.tf", project("b", "var.gates.strict.name", "{ java = var.profiles.java_child.name, go = var.profiles.java_builtin_child.name }"))
    write(projects / "s2/c.tf", project("c", "var.gates.strict_copy.name"))
    write(projects / "s2/d.tf", project("d", "var.gates.strict_copy.name"))
    write(projects / "s2/outputs.tf", 'output "projects" {\n  value = {}\n}\n')
    write(envs / "test/projects/s3/e.tf", project("e", "var.gates.extra.name"))
    return repo


def test_find_gates_and_profiles(root: Path) -> None:
    config, projects, envs = root / "data", root / "data/projects", root / "environments"
    loaded = load_projects([projects, envs / "test/projects"])
    assert project_dirs(at(root)) == [projects, envs / "test/projects"]
    assert loaded["a"]["quality_gate"] == "team" and loaded["a"]["quality_profiles"] == {"java": "java_teamp"}, "through local.team"
    got = {c["id"]: c for c in find(config, loaded)}
    assert sorted(got) == ["gate:strict", "gate:unused", "profile:java_lone", "profile:py_lone"], sorted(got)
    assert got["gate:strict"]["rule"] == "duplicate" and got["gate:strict"]["merge_into"] == "strict_copy", "most used wins"
    assert got["gate:unused"]["cleanup_exempt"] == "audit until 2026-03-01", "carried for split_exempt"
    assert got["gate:unused"]["rule"] == "unused" and got["gate:unused"]["file"] == str(config / "quality_gates/unused.tf")


def test_a_string_template_in_a_project_file_is_refused(root: Path) -> None:
    write(root / "data/projects/s2/bad.tf", 'module "bad" {\n  key = "bad"\n  name = "${var.x}y"\n}\n')
    with pytest.raises(CandidatesError):
        load_projects([root / "data/projects"])


def test_split_exempt() -> None:
    keep, exempt = split_exempt([BASE | {"cleanup_exempt": "audit until 2026-03-01"}, dict(BASE)], date(2026, 3, 1))
    assert keep == [BASE] and exempt == [BASE | {"reason": "audit", "until": "2026-03-01"}], (keep, exempt)
    keep, exempt = split_exempt([BASE | {"cleanup_exempt": "audit until 2026-03-01"}], date(2026, 3, 2))
    assert not exempt and keep[0]["evidence"] == "no project uses it; exemption expired 2026-03-01: audit", keep


@pytest.mark.parametrize("bad", ["audit", "until 2026-03-01", "audit until 2026-13-01", "audit until 1.3.2026"])
def test_a_malformed_exemption_is_refused(bad: str) -> None:
    with pytest.raises(CandidatesError):
        split_exempt([BASE | {"cleanup_exempt": bad}], date(2026, 1, 1))


def test_project_rule() -> None:
    assert project_rule(None, None, NOW, 180) == ("never_analyzed", "never analyzed")
    assert project_rule("2025-12-01T00:00:00+0000", "10", NOW, 180) == ("stale", "last analysis 2025-12-01 (212 days ago)")
    assert project_rule("2026-01-02T00:00:00+0200", "0", NOW, 180) == ("empty", "0 lines of code"), "180 days is not stale yet"
    assert project_rule("2026-06-30T00:00:00+0000", None, NOW, 180) == ("", ""), "no ncloc measure: keep"


def test_find_projects() -> None:
    files: dict[str, Json] = {"a": {"file": "projects/s1/a.yaml", "folder": "s1", "cleanup_exempt": "pilot until 2026-12-31"},
                              "b": {"file": "projects/s1/b.yaml", "folder": "s1", "cleanup_exempt": None},
                              "new": {"file": "projects/s1/new.yaml", "folder": "s1", "cleanup_exempt": None}}
    usage: list[Json] = [{"key": "b", "lastAnalysisDate": "2026-06-30T00:00:00+0000", "ncloc": "5"}, {"key": "a"}, {"key": "z", "name": "Z"}]
    found = find_projects(files, usage, NOW, 180)
    assert [(c["id"], c["rule"], c["folder"]) for c in found] == [("project:a", "never_analyzed", "s1"), ("project:z", "unmanaged", "")], found
    assert found[0]["cleanup_exempt"] == "pilot until 2026-12-31" and found[1]["name"] == "Z", "not in SonarQube yet (new): skipped"
