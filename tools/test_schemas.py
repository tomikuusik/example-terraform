import tempfile
from pathlib import Path

import jsonschema

from tools.lib.common import Json
from tools.lib.platform import FILES
from tools.schemas import build_issue_form, build_schemas, collect, unread


def valid(schema: Json, data: Json) -> bool:
    return not list(jsonschema.Draft7Validator(schema).iter_errors(data))


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        platform, config, projects = Path(tmp, "platform"), Path(tmp, "config"), Path(tmp, "projects")
        for folder in (platform, config / "quality_profiles", config / "quality_gates", config / "applications", projects / "s1", projects / "_cleanup"):
            folder.mkdir(parents=True)
        (platform / FILES["conventions"]).write_text('variable "conventions" {\n  default = {\n    permission_sets = { dev = ["user"] }\n'
                                                     '    standard_groups = { "sonar-users" = "dev" }\n    project_key_pattern = "^[a-z]+:\\\\S+$"\n  }\n}\n')
        (platform / FILES["alm"]).write_text('variable "alm" {\n  default = { gh = { url = "u", app_id = "1", client_id = "c" } }\n}\n')
        d = collect(platform, config, projects)
        assert d["teams"] == ["s1"], d["teams"]
        assert (d["permission_sets"], d["standard_groups"], d["alm"], d["key_pattern"]) == (["dev"], ["sonar-users"], ["gh"], r"^[a-z]+:\S+$"), d
        assert "_cleanup" not in build_issue_form(d)

        # SQ-30: files OpenTofu would silently skip
        for f in ("s1/a_b.yaml", "s1/_team.yml", ".gitkeep"):
            Path(projects, f).write_text("")
        (config / "quality_gates/g.yaml").write_text("")
        assert unread(config, projects) == []
        for f in ("s1/a_c.yml", "s1/sub/a_d.yaml", "a_e.yaml"):
            Path(projects, f).parent.mkdir(exist_ok=True)
            Path(projects, f).write_text("")
        (config / "quality_gates/h.yml").write_text("")
        assert unread(config, projects) == [config / "quality_gates/h.yml", *(projects / f for f in ("a_e.yaml", "s1/a_c.yml", "s1/sub/a_d.yaml"))], unread(config, projects)

    schemas = build_schemas(d)
    project = schemas["project.schema.json"]
    multi: Json = {"key": "a:b", "name": "B", "multi_settings": {"sonar.exclusions": ["**/gen/**", "**/*.min.js"]},
             "field_settings": {"sonar.issue.ignore.multicriteria": [{"ruleKey": "java:S1", "resourceKey": "**/legacy/**"}]}}
    assert valid(project, multi), "multi-value and field-set settings"
    assert not valid(project, multi | {"multi_settings": {"sonar.exclusions": "**/gen/**"}}), "a list, not a string"
    assert not valid(project, multi | {"field_settings": {"other.key": [{"a": "b"}]}}), "sonar.* keys only"
    assert valid(schemas["team.schema.json"], {"multi_settings": {"sonar.exclusions": ["x"]}}), "team defaults too"

    # Managed in the UI / by the deployment, not in data files.
    profile, gate = schemas["quality_profile.schema.json"], schemas["quality_gate.schema.json"]
    base = {"name": "P", "language": "java", "is_default": False}
    assert valid(profile, base | {"parent": "Sonar way", "editors": {"groups": ["g"]}})
    assert valid(profile, base | {"language": "terraform"}), "any language the instance has"
    assert not valid(profile, base | {"rules": {"activate": {"java:S1": {}}}}), "profile rules are tuned in the UI"
    assert not valid(gate, {"name": "G", "is_default": False, "editors": {"groups": ["g"]}}), "no gate editors"
    assert "rule.schema.json" not in schemas, "custom rules are made in the UI"

    # The provider cannot handle these: they would fail the apply (platform data: modules/stack validations).
    login = project["properties"]["user_roles"]["propertyNames"]
    assert jsonschema.Draft7Validator(login).is_valid("ci-bot") and not jsonschema.Draft7Validator(login).is_valid("User.Mixed"), "provider bug"
    links = jsonschema.Draft7Validator(project["properties"]["links"])
    for name in ("homepage", "CI", "Issue", "scm", "SCM_Dev"):
        assert not links.is_valid({name: "https://x"}), f"SQ-47: built-in link type {name}"
    assert all(links.is_valid({n: "https://x"}) for n in ("Runbook", "homepage2", "my ci", "scm-dev")), "other names stay"
    assert {"conventions.schema.json", "instance.schema.json", "alm.schema.json"}.isdisjoint(schemas), "platform data is HCL"


if __name__ == "__main__":
    main()
