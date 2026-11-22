import tempfile
from datetime import date
from pathlib import Path

from tools.candidates import CandidatesError, find, gate_actions, load_overrides, load_projects, split_exempt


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
        config, projects, envs = root / "config", root / "projects", root / "environments"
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
        for p, text in {
            "base": "name: Base\nis_default: false\n",
            "child": "name: Child\nis_default: false\nparent: Base\n",
            "lone": "name: Lone\nis_default: false\n",
            "dflt": "name: Dflt\nis_default: true\n",
            "teamp": "name: TeamP\nis_default: false\n",
        }.items():
            write(config / f"quality_profiles/java/{p}.yaml", f"language: java\n{text}")
        write(config / "quality_profiles/py/lone.yaml", "language: py\nname: Lone\nis_default: false\n")
        write(projects / "s1/_team.yml", "quality_gate: team\nquality_profiles: {java: teamp}\n")
        write(projects / "s1/a.yaml", "key: a\nname: A\n")
        write(projects / "s2/b.yaml", "key: b\nname: B\nquality_gate: strict\nquality_profiles: {java: child}\n")
        write(projects / "s2/c.yaml", "key: c\nname: C\nquality_gate: strict-copy\n")
        write(projects / "s2/d.yaml", "key: d\nname: D\nquality_gate: strict-copy\n")
        write(envs / "test/projects/s3/e.yaml", "key: e\nname: E\nquality_gate: extra\n")
        write(envs / "test/main.tf", 'module "stack" {\n  data_dir = "${path.root}/../.."\n  project_overrides = { "a" = { quality_gate = "env" } }\n}\n')

        dirs = [projects, envs / "test/projects"]
        got = {c["id"]: c for c in find(config, load_projects(dirs), load_overrides(envs))}
        assert sorted(got) == ["gate:strict", "gate:unused", "profile:java/lone", "profile:py/lone"], sorted(got)
        assert got["gate:strict"]["rule"] == "duplicate" and got["gate:strict"]["merge_into"] == "strict-copy", "most used wins"
        assert got["gate:unused"]["cleanup_exempt"] == "audit until 2026-03-01", "carried for split_exempt"
        assert got["gate:unused"]["rule"] == "unused" and got["gate:unused"]["file"] == str(config / "quality_gates/unused.yaml")
        # default, team (_team.yml), env (override), extra (extra projects dir), base (a parent), dflt, teamp: kept

        write(envs / "bad/main.tf", 'module "stack" {\n  project_overrides = { "a" = { quality_gate = "${var.x}" } }\n}\n')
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


if __name__ == "__main__":
    main()
