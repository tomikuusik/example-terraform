import json
import tempfile
from pathlib import Path

import jsonschema

from tools.lib.common import Json
from tools.schemas import build_issue_form, build_schemas, collect, unread


def valid(schema: Json, data: Json) -> bool:
    return not list(jsonschema.Draft7Validator(schema).iter_errors(data))


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        env, config = Path(tmp, "environments/main"), Path(tmp, "data")
        projects = config / "projects"
        for folder in (env, config / "quality_profiles", config / "quality_gates", config / "applications", projects / "s1", projects / "_cleanup"):
            folder.mkdir(parents=True)
        empty = collect(env, config)
        assert (empty["permission_sets"], empty["alm"], empty["key_pattern"]) == ([], [], r"^[A-Za-z0-9_.:-]+$"), "no tfvars yet: nothing to offer"
        (env.parent / "base.tfvars.json").write_text(json.dumps({
            "permission_sets": {"dev": ["user"], "old": ["user"]}, "standard_groups": {"sonar-users": "dev"},
            "project_key_pattern": r"^[a-z]+:\S+$", "alm": {"gh": {"url": "u", "app_id": "1", "client_id": "c"}}}))
        (env / "terraform.auto.tfvars.json").write_text(json.dumps({"permission_sets": {"old": None}, "alm": {"gh2": {"managed": False}}}))
        d = collect(env, config)
        assert d["teams"] == ["s1"], d["teams"]
        assert (d["permission_sets"], d["standard_groups"], d["alm"], d["key_pattern"]) == (["dev"], ["sonar-users"], ["gh", "gh2"], r"^[a-z]+:\S+$"), \
            "the environment's file over the base: keys added and removed"
        assert "_cleanup" not in build_issue_form(d)

        for f in ("s1/a_b.tf", "s1/_team.tf", ".gitkeep"):
            Path(projects, f).write_text("")
        (config / "quality_gates/g.tf").write_text('module "strict" {\n  name = "Strict"\n}\n')
        (config / "quality_profiles/java_p.tf").write_text('module "java_p" {\n  language = "java"\n}\n')
        (config / "applications/app.tf").write_text('module "app_1" {\n  key = "app:1"\n}\n')
        assert unread(config) == []
        for f in ("s1/a_c.yaml", "s1/sub/a_d.tf", "a_e.tf"):
            Path(projects, f).parent.mkdir(exist_ok=True)
            Path(projects, f).write_text("")
        (config / "quality_gates/h.yml").write_text("")
        assert unread(config) == [*(projects / f for f in ("a_e.tf", "s1/a_c.yaml", "s1/sub/a_d.tf")), config / "quality_gates/h.yml"], unread(config)
        h = collect(env, config)
        assert (h["gates"], h["profiles"], h["applications"]) == (["strict"], {"java": ["java_p"]}, ["app:1"]), "SQ-77: names from the HCL data"

    schemas = build_schemas(d)
    project = schemas["project.schema.json"]
    multi: Json = {"key": "a:b", "name": "B", "multi_settings": {"sonar.exclusions": ["**/gen/**", "**/*.min.js"]},
             "field_settings": {"sonar.issue.ignore.multicriteria": [{"ruleKey": "java:S1", "resourceKey": "**/legacy/**"}]}}
    assert valid(project, multi), "multi-value and field-set settings"
    assert not valid(project, multi | {"multi_settings": {"sonar.exclusions": "**/gen/**"}}), "a list, not a string"
    assert not valid(project, multi | {"field_settings": {"other.key": [{"a": "b"}]}}), "sonar.* keys only"
    assert valid(schemas["team.schema.json"], {"multi_settings": {"sonar.exclusions": ["x"]}}), "team defaults too"

    profile, gate = schemas["quality_profile.schema.json"], schemas["quality_gate.schema.json"]
    base = {"name": "P", "language": "java", "is_default": False}
    assert valid(profile, base | {"parent": "Sonar way", "editors": {"groups": ["g"]}})
    assert valid(profile, base | {"language": "terraform"}), "any language the instance has"
    rules = {"activate": {"java:S1": {}, "Web:BoldCheck": {"severity": "MAJOR", "params": {"max": "3"}}, "common-java:X": {}}, "deactivate": ["java:S2"]}
    assert valid(profile, base | {"rules": rules}), "SQ-68: rules relative to the parent"
    assert not valid(profile, base | {"rules": {"activate": {"java:S1": {"severity": "HIGH"}}}}), "severity INFO..BLOCKER"
    assert not valid(profile, base | {"rules": {"activate": {"S1": {}}}}), "<repository>:<rule>"
    assert not valid(profile, base | {"rules": {"activate": {"java:S1": {"params": {"max": 3}}}}}), "params are strings"
    assert not valid(gate, {"name": "G", "is_default": False, "editors": {"groups": ["g"]}}), "no gate editors"
    assert "rule.schema.json" not in schemas, "custom rules are made in the UI"

    login = project["properties"]["user_roles"]["propertyNames"]
    assert jsonschema.Draft7Validator(login).is_valid("ci-bot") and not jsonschema.Draft7Validator(login).is_valid("User.Mixed"), "provider bug"
    links = jsonschema.Draft7Validator(project["properties"]["links"])
    for name in ("homepage", "CI", "Issue", "scm", "SCM_Dev"):
        assert not links.is_valid({name: "https://x"}), f"SQ-47: built-in link type {name}"
    assert all(links.is_valid({n: "https://x"}) for n in ("Runbook", "homepage2", "my ci", "scm-dev")), "other names stay"
    assert {"conventions.schema.json", "instance.schema.json", "alm.schema.json"}.isdisjoint(schemas), "platform data is the root's tfvars"


if __name__ == "__main__":
    main()
