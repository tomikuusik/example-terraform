from pathlib import Path

import pytest

from sonar_iac.approve_cleanup import ApproveError, approve
from sonar_iac.folders import stale
from sonar_iac.hcl import modules
from tests.helpers import at, gate, profile, project, write


@pytest.fixture
def root(repo: Path) -> Path:
    q, pr = repo / "data/quality_gates", repo / "data/projects"
    write(q / "default.tf", gate("default", "Default", default=True, threshold="80"))
    write(q / "strict.tf", gate("strict", "Strict", threshold="80"))
    write(q / "used.tf", gate("used", "Used"))
    write(q / "unused.tf", gate("unused", "Unused"))
    write(q / "kept.tf", gate("kept", "Kept", exempt="audit until 2999-01-01"))
    write(repo / "data/quality_profiles/java_lone.tf", profile("java_lone", "Lone"))
    write(repo / "data/applications/app.tf", 'module "app" {\n  key      = "app"\n  projects = [var.projects["A:x"], var.projects["A:y"]]\n}\n')
    write(pr / "s1/_team.tf", "locals {\n  team = {\n    quality_gate = var.gates.strict.name # team gate\n  }\n}\n")
    write(pr / "s1/a.tf", project("A:x", "local.team.quality_gate"))
    write(pr / "s2/b.tf", project("A:y", "var.gates.strict.name"))
    write(pr / "s2/c.tf", project("A:z", "var.gates.used.name"))
    write(pr / "s2/d.tf", project("A:w", "var.gates.strict_old.name"))
    for env in ("main", "test", "example"):
        write(repo / f"environments/{env}/main.tf", "")
    return repo


@pytest.mark.parametrize(("cid", "why"), [
    ("gate:used", "no longer a cleanup candidate"), ("gate:kept", "no longer a cleanup candidate"),
    ("gate:default", "no longer a cleanup candidate"), ("project:A:nofile", "unmanaged"), ("user:x", "unknown candidate")])
def test_refused(root: Path, cid: str, why: str) -> None:
    with pytest.raises(ApproveError, match=why):
        approve(at(root), cid)


def test_merge_a_duplicate_gate(root: Path) -> None:
    q, pr = root / "data/quality_gates", root / "data/projects"
    title, notes = approve(at(root), "gate:strict")
    assert title == "Cleanup: merge quality gate Strict into default", title
    assert "quality_gate = var.gates.default.name # team gate" in (pr / "s1/_team.tf").read_text(), "comment kept"
    assert modules(pr / "s2")["A_y"]["quality_gate"] == "${var.gates.default.name}" and not (q / "strict.tf").exists()
    assert modules(pr / "s2")["A_w"]["quality_gate"] == "${var.gates.strict_old.name}", "another gate whose name starts the same"
    assert "2 file(s)" in notes, notes


def test_delete_an_unused_gate(root: Path) -> None:
    title, notes = approve(at(root), "gate:unused")
    assert not (root / "data/quality_gates/unused.tf").exists() and "the apply deletes the gate" in notes


def test_delete_a_profile(root: Path) -> None:
    title, notes = approve(at(root), "profile:java_lone")
    assert title == "Cleanup: delete quality profile Lone (java_lone)" and not (root / "data/quality_profiles/java_lone.tf").exists()
    assert "tofu -chdir=environments/main state rm 'module.profiles.module.java_lone'" in notes, notes
    assert "environments/test state rm" in notes
    assert "environments/example" not in notes, "CI never applies example: no state rm there"


def test_delete_a_project(root: Path) -> None:
    title, notes = approve(at(root), "project:A:x")
    assert title == "Cleanup: delete project A:x" and not (root / "data/projects/s1/a.tf").exists()
    assert modules(root / "data/applications")["app"]["projects"] == ['${var.projects["A:y"]}']
    assert "tofu -chdir=environments/test state rm 'module.team_s1.module.A_x'" in notes, notes
    assert not stale(at(root)), "generated files follow"
