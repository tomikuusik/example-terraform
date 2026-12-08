import tempfile
from pathlib import Path

import yaml

from bootstrap.generate.profile_rules import update, with_rules


def rule(inherit: str = "NONE", severity: str = "MAJOR") -> dict[str, object]:
    return {"inherit": inherit, "severity": severity, "params": {}, "default_severity": "MAJOR", "default_params": {}}


def main() -> None:
    head = "# yaml-language-server: $schema=../../../schemas/quality_profile.schema.json\nname: P  # keep\nlanguage: java\n"
    old = head + "rules:\n  activate:\n\n    java:S1: {}\n# about editors\neditors:\n  groups: [g]\n"
    new = with_rules(old, {"activate": {"java:S2": {}}})
    assert new == head + "# about editors\neditors:\n  groups: [g]\nrules:\n  activate:\n    java:S2: {}\n", new
    assert with_rules(new, {}) == head + "# about editors\neditors:\n  groups: [g]\n", "empty rules: no block"
    assert with_rules("name: P", {}) == "name: P\n"

    snapshot = [
        {"key": "sw", "name": "Sonar way", "language": "java", "isBuiltIn": True, "active_rules": {"java:S1": rule(), "java:S3": rule()}},
        {"key": "p", "name": "P", "language": "java", "isBuiltIn": False, "parentKey": "sw",
         "active_rules": {"java:S1": rule("INHERITED"), "java:S2": rule(severity="BLOCKER")}},
        {"key": "q", "name": "Q", "language": "java", "isBuiltIn": False},
    ]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "data/quality_profiles/java").mkdir(parents=True)
        files = {s: root / f"data/quality_profiles/java/{s}.yaml" for s in ("p", "q", "gone")}
        files["p"].write_text(head + "parent: Sonar way\n")
        files["q"].write_text("name: Q\nlanguage: java\n")
        files["gone"].write_text("name: Gone\nlanguage: java\n")
        written, problems = update(root, snapshot)
        assert written == [files["p"]], written
        assert yaml.safe_load(files["p"].read_text())["rules"] == {"activate": {"java:S2": {"severity": "BLOCKER"}}, "deactivate": ["java:S3"]}
        assert files["p"].read_text().startswith(head + "parent: Sonar way\n"), "the rest of the file stays"
        assert len(problems) == 2 and "Gone" in problems[0] and "no active rules for 'Q'" in problems[1], problems
        assert update(root, snapshot)[0] == [], "a second run changes nothing"


if __name__ == "__main__":
    main()
