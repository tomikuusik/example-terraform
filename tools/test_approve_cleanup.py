import tempfile
from pathlib import Path

from tools.approve_cleanup import ApproveError, approve
from tools.lib.common import load_yaml

COND = "conditions:\n  - {metric: new_coverage, op: LT, threshold: '80'}\n"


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
        write(q / "default.yaml", f"name: Default\nis_default: true\n{COND}")
        write(q / "strict.yaml", f"name: Strict\nis_default: false\n{COND}")  # same as the default: merged into it
        write(q / "used.yaml", "name: Used\nis_default: false\n")
        write(q / "unused.yaml", "name: Unused\nis_default: false\n")
        write(q / "kept.yaml", "name: Kept\nis_default: false\ncleanup_exempt: audit until 2999-01-01\n")
        write(root / "data/quality_profiles/java/lone.yaml", "language: java\nname: Lone\nis_default: false\n")
        write(root / "data/applications/app.yaml", "name: App\nprojects:\n  - A:x\n  - A:y\n")
        write(pr / "s1/_defaults.yml", "quality_gate: strict # folder gate\n")
        write(pr / "s2/web/_defaults.yml", "quality_gate: strict\n")
        write(pr / "s1/a.yaml", "key: A:x\nname: X\n")
        write(pr / "s2/b.yaml", "key: A:y\nname: Y\nquality_gate: 'strict'\n")
        write(pr / "s2/c.yaml", "key: A:z\nname: Z\nquality_gate: used\n")
        for env in ("main", "test"):
            write(root / f"environments/{env}/main.tf", 'module "data" {\n  project_overrides = {}\n}\n')
        write(root / "environments/test/main.tf", 'module "data" {\n  project_overrides = { "A:z" = { quality_gate = "strict" } }\n}\n')

        refused(root, "gate:used", "no longer a cleanup candidate")
        refused(root, "gate:kept", "no longer a cleanup candidate")  # exempt
        refused(root, "gate:default", "no longer a cleanup candidate")  # the default is never merged away
        refused(root, "project:A:nofile", "unmanaged")
        refused(root, "user:x", "unknown candidate")

        title, notes = approve(root, "gate:strict")
        assert title == "Cleanup: merge quality gate Strict into default", title
        assert (pr / "s1/_defaults.yml").read_text() == "quality_gate: default # folder gate\n", "comment kept"
        assert load_yaml(pr / "s2/web/_defaults.yml")["quality_gate"] == "default", "a nested folder's defaults too"
        assert load_yaml(pr / "s2/b.yaml")["quality_gate"] == "default" and not (q / "strict.yaml").exists()
        assert "3 file(s)" in notes and "`environments/test/main.tf`" in notes and "main/main.tf" not in notes, notes

        title, notes = approve(root, "gate:unused")
        assert not (q / "unused.yaml").exists() and "the apply deletes the gate" in notes

        title, notes = approve(root, "profile:java/lone")
        assert title == "Cleanup: delete quality profile Lone (java)" and not (root / "data/quality_profiles/java/lone.yaml").exists()
        assert "tofu -chdir=environments/main state rm 'module.stack.sonarqube_qualityprofile.this[\"java/lone\"]'" in notes, notes
        assert "environments/test state rm" in notes

        title, notes = approve(root, "project:A:x")
        assert title == "Cleanup: delete project A:x" and not (pr / "s1/a.yaml").exists()
        assert load_yaml(root / "data/applications/app.yaml")["projects"] == ["A:y"]
        assert "tofu -chdir=environments/test state rm 'module.stack.module.project[\"A:x\"]'" in notes, notes


if __name__ == "__main__":
    main()
