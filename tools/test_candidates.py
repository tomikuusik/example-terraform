import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

from tools.candidates import CandidatesError, find, find_projects, gate_actions, load_projects, project_rule, split_exempt
from tools.lib.common import Json


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def gate(m: str, name: str, default: bool = False, threshold: str | None = None, exempt: str = "") -> str:
    cond = f'  conditions = [{{ metric = "new_coverage", op = "LT", threshold = "{threshold}" }}]\n' if threshold else ""
    return f'module "{m}" {{\n  name = "{name}"\n  is_default = {str(default).lower()}\n{cond}' + (f'  cleanup_exempt = "{exempt}"\n' if exempt else "") + "}\n"


def profile(m: str, name: str, language: str = "java", parent: str = "", default: bool = False) -> str:
    return f'module "{m}" {{\n  name = "{name}"\n  language = "{language}"\n  is_default = {str(default).lower()}\n' + (f"  parent = {parent}\n" if parent else "") + "}\n"


def project(key: str, gate: str = "", profiles: str = "") -> str:
    m = key.replace(":", "_")
    return f'module "{m}" {{\n  key = "{key}"\n' + (f"  quality_gate = {gate}\n" if gate else "") + (f"  quality_profiles = {profiles}\n" if profiles else "") + "}\n"


def main() -> None:
    assert gate_actions({"a": [("m", "LT", "1")], "b": [("m", "LT", "1")], "c": []}, {}, {"b": True}, {"a": 2}) == {
        "a": ("merge", "b"),
        "b": ("keep", ""),
        "c": ("delete", ""),
    }, "built-in wins as merge target, even unused"

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        config, projects, envs = root / "data", root / "data/projects", root / "environments"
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

        loaded = load_projects([projects, envs / "test/projects"])
        assert loaded["a"]["quality_gate"] == "team" and loaded["a"]["quality_profiles"] == {"java": "java_teamp"}, "through local.team"
        got = {c["id"]: c for c in find(config, loaded)}
        assert sorted(got) == ["gate:strict", "gate:unused", "profile:java_lone", "profile:py_lone"], sorted(got)
        assert got["gate:strict"]["rule"] == "duplicate" and got["gate:strict"]["merge_into"] == "strict_copy", "most used wins"
        assert got["gate:unused"]["cleanup_exempt"] == "audit until 2026-03-01", "carried for split_exempt"
        assert got["gate:unused"]["rule"] == "unused" and got["gate:unused"]["file"] == str(config / "quality_gates/unused.tf")

        write(projects / "s2/bad.tf", 'module "bad" {\n  key = "bad"\n  name = "${var.x}y"\n}\n')
        try:
            load_projects([projects])
        except CandidatesError:
            pass
        else:
            raise AssertionError("a string template in a project file is refused")

    base = {"id": "gate:x", "file": "x.yaml", "evidence": "no project uses it"}
    keep, exempt = split_exempt([base | {"cleanup_exempt": "audit until 2026-03-01"}, dict(base)], date(2026, 3, 1))
    assert keep == [base] and exempt == [base | {"reason": "audit", "until": "2026-03-01"}], (keep, exempt)
    keep, exempt = split_exempt([base | {"cleanup_exempt": "audit until 2026-03-01"}], date(2026, 3, 2))
    assert not exempt and keep[0]["evidence"] == "no project uses it; exemption expired 2026-03-01: audit", keep
    for bad in ("audit", "until 2026-03-01", "audit until 2026-13-01", "audit until 1.3.2026"):
        try:
            split_exempt([base | {"cleanup_exempt": bad}], date(2026, 1, 1))
        except CandidatesError:
            continue
        raise AssertionError(f"should have failed: {bad}")

    now = datetime(2026, 7, 1, tzinfo=timezone.utc)
    assert project_rule(None, None, now, 180) == ("never_analyzed", "never analyzed")
    assert project_rule("2025-12-01T00:00:00+0000", "10", now, 180) == ("stale", "last analysis 2025-12-01 (212 days ago)")
    assert project_rule("2026-01-02T00:00:00+0200", "0", now, 180) == ("empty", "0 lines of code"), "180 days is not stale yet"
    assert project_rule("2026-06-30T00:00:00+0000", None, now, 180) == ("", ""), "no ncloc measure: keep"
    files: dict[str, Json] = {"a": {"file": "projects/s1/a.yaml", "folder": "s1", "cleanup_exempt": "pilot until 2026-12-31"},
             "b": {"file": "projects/s1/b.yaml", "folder": "s1", "cleanup_exempt": None},
             "new": {"file": "projects/s1/new.yaml", "folder": "s1", "cleanup_exempt": None}}
    usage: list[Json] = [{"key": "b", "lastAnalysisDate": "2026-06-30T00:00:00+0000", "ncloc": "5"}, {"key": "a"}, {"key": "z", "name": "Z"}]
    found = find_projects(files, usage, now, 180)
    assert [(c["id"], c["rule"], c["folder"]) for c in found] == [("project:a", "never_analyzed", "s1"), ("project:z", "unmanaged", "")], found
    assert found[0]["cleanup_exempt"] == "pilot until 2026-12-31" and found[1]["name"] == "Z", "not in SonarQube yet (new): skipped"


if __name__ == "__main__":
    main()
