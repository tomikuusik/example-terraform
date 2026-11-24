import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

from tools.candidates import CandidatesError, find, find_projects, gate_actions, load_overrides, load_projects, project_rule, split_exempt
from tools.lib.common import Json


def cond(threshold: str) -> str:
    return f"conditions:\n  - {{metric: new_coverage, op: LT, threshold: '{threshold}'}}\n"


COND = cond("80")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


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
            "default": "name: Default\nis_default: true\n",
            "strict": f"name: Strict\nis_default: false\n{COND}",
            "strict-copy": f"name: Strict copy\nis_default: false\n{COND}",
            "team": f"name: Team\nis_default: false\n{cond('1')}",
            "env": f"name: Env\nis_default: false\n{cond('2')}",
            "extra": f"name: Extra\nis_default: false\n{cond('3')}",
            "unused": "name: Unused\nis_default: false\ncleanup_exempt: audit until 2026-03-01\n",
        }.items():
            write(config / f"quality_gates/{g}.yaml", text)
        write(config / "quality_gates/slash.yaml", "name: Gate 1/A\nis_default: false\n")  # its use is unknown
        write(config / "quality_profiles/java/slash.yaml", "language: java\nname: Java/Strict\nis_default: false\n")
        for p, text in {
            "base": "name: Base\nis_default: false\n",
            "child": "name: Child\nis_default: false\nparent: Base\n",
            "lone": "name: Lone\nis_default: false\n",
            "dflt": "name: Dflt\nis_default: true\n",
            "teamp": "name: TeamP\nis_default: false\n",
        }.items():
            write(config / f"quality_profiles/java/{p}.yaml", f"language: java\n{text}")
        write(config / "quality_profiles/py/lone.yaml", "language: py\nname: Lone\nis_default: false\n")
        write(projects / "s1/_defaults.yml", "quality_gate: team\nquality_profiles: {java: teamp}\n")
        write(projects / "s1/a.yaml", "key: a\nname: A\n")
        write(projects / "s2/b.yaml", "key: b\nname: B\nquality_gate: strict\nquality_profiles: {java: child}\n")
        write(projects / "s2/c.yaml", "key: c\nname: C\nquality_gate: strict-copy\n")
        write(projects / "s2/d.yaml", "key: d\nname: D\nquality_gate: strict-copy\n")
        write(envs / "test/projects/s3/e.yaml", "key: e\nname: E\nquality_gate: extra\n")
        write(envs / "test/projects/s1/deep/f.yaml", "key: f\nname: F\n")
        write(envs / "test/main.tf", 'module "data" {\n  data_dir = "${path.root}/../.."\n  project_overrides = { "a" = { quality_gate = "env" } }\n}\n')

        dirs = [projects, envs / "test/projects"]
        loaded = load_projects(dirs)
        assert (loaded["f"]["folder"], loaded["f"]["quality_gate"], loaded["f"]["quality_profiles"]) == ("s1/deep", "team", {"java": "teamp"}), \
            "an environment's nested folder inherits data/projects' folders above it"
        got = {c["id"]: c for c in find(config, loaded, load_overrides(envs))}
        assert sorted(got) == ["gate:strict", "gate:unused", "profile:java/lone", "profile:py/lone"], sorted(got)
        assert got["gate:strict"]["rule"] == "duplicate" and got["gate:strict"]["merge_into"] == "strict-copy", "most used wins"
        assert got["gate:unused"]["cleanup_exempt"] == "audit until 2026-03-01", "carried for split_exempt"
        assert got["gate:unused"]["rule"] == "unused" and got["gate:unused"]["file"] == str(config / "quality_gates/unused.yaml")
        # default, team (_defaults.yml), env (override), extra (extra projects dir), base (a parent), dflt, teamp: kept

        write(envs / "bad/main.tf", 'module "data" {\n  project_overrides = { "a" = { quality_gate = "${var.x}" } }\n}\n')
        try:
            load_overrides(envs)
        except CandidatesError:
            pass
        else:
            raise AssertionError("an expression in project_overrides is refused")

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
