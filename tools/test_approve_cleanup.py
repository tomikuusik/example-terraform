import tempfile
from pathlib import Path

from tools.approve_cleanup import ApproveError, approve
from tools.folders import stale
from tools.lib.hcl import modules
from tools.test_candidates import gate, profile, project


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def refused(root: Path, cid: str, why: str) -> None:
    try:
        approve(root, cid)
    except ApproveError as e:
        assert why in str(e), e
        return
    raise AssertionError(f"{cid} should be refused")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        q, pr = root / "data/quality_gates", root / "data/projects"
        write(q / "default.tf", gate("default", "Default", default=True, threshold="80"))
        write(q / "strict.tf", gate("strict", "Strict", threshold="80"))
        write(q / "used.tf", gate("used", "Used"))
        write(q / "unused.tf", gate("unused", "Unused"))
        write(q / "kept.tf", gate("kept", "Kept", exempt="audit until 2999-01-01"))
        write(root / "data/quality_profiles/java_lone.tf", profile("java_lone", "Lone"))
        write(root / "data/applications/app.tf", 'module "app" {\n  key      = "app"\n  projects = [var.projects["A:x"], var.projects["A:y"]]\n}\n')
        write(pr / "s1/_team.tf", "locals {\n  team = {\n    quality_gate = var.gates.strict.name # team gate\n  }\n}\n")
        write(pr / "s1/a.tf", project("A:x", "local.team.quality_gate"))
        write(pr / "s2/b.tf", project("A:y", "var.gates.strict.name"))
        write(pr / "s2/c.tf", project("A:z", "var.gates.used.name"))
        write(pr / "s2/d.tf", project("A:w", "var.gates.strict_old.name"))
        for env in ("main", "test", "example"):
            write(root / f"environments/{env}/main.tf", "")

        refused(root, "gate:used", "no longer a cleanup candidate")
        refused(root, "gate:kept", "no longer a cleanup candidate")
        refused(root, "gate:default", "no longer a cleanup candidate")
        refused(root, "project:A:nofile", "unmanaged")
        refused(root, "user:x", "unknown candidate")

        title, notes = approve(root, "gate:strict")
        assert title == "Cleanup: merge quality gate Strict into default", title
        assert "quality_gate = var.gates.default.name # team gate" in (pr / "s1/_team.tf").read_text(), "comment kept"
        assert modules(pr / "s2")["A_y"]["quality_gate"] == "${var.gates.default.name}" and not (q / "strict.tf").exists()
        assert modules(pr / "s2")["A_w"]["quality_gate"] == "${var.gates.strict_old.name}", "another gate whose name starts the same"
        assert "2 file(s)" in notes, notes

        title, notes = approve(root, "gate:unused")
        assert not (q / "unused.tf").exists() and "the apply deletes the gate" in notes

        title, notes = approve(root, "profile:java_lone")
        assert title == "Cleanup: delete quality profile Lone (java_lone)" and not (root / "data/quality_profiles/java_lone.tf").exists()
        assert "tofu -chdir=environments/main state rm 'module.profiles.module.java_lone'" in notes, notes
        assert "environments/test state rm" in notes
        assert "environments/example" not in notes, "CI never applies example: no state rm there"

        title, notes = approve(root, "project:A:x")
        assert title == "Cleanup: delete project A:x" and not (pr / "s1/a.tf").exists()
        assert modules(root / "data/applications")["app"]["projects"] == ['${var.projects["A:y"]}']
        assert "tofu -chdir=environments/test state rm 'module.team_s1.module.A_x'" in notes, notes
        assert not stale(root), "generated files follow"


if __name__ == "__main__":
    main()
