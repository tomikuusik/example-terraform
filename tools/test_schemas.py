import tempfile
from pathlib import Path

import jsonschema

from tools.lib.common import Json
from tools.schemas import build_issue_form, build_schemas, collect, unread


def valid(schema: Json, data: Json) -> bool:
    return not list(jsonschema.Draft7Validator(schema).iter_errors(data))


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        platform, config = Path(tmp, "platform"), Path(tmp, "data")
        projects = config / "projects"
        for folder in (platform, config / "quality_profiles", config / "quality_gates", config / "applications", projects / "s1/web", projects / "_cleanup/x"):
            folder.mkdir(parents=True)
        (platform / "variables.tf").write_text('variable "conventions" {\n  default = {\n    permission_sets = { dev = ["user"] }\n'
                                               '    standard_groups = { "sonar-users" = "dev" }\n    project_key_pattern = "^[a-z]+:\\\\S+$"\n  }\n}\n\n'
                                               'variable "alm" {\n  default = { gh = { url = "u", app_id = "1", client_id = "c" } }\n}\n')
        d = collect(platform / "variables.tf", config)
        assert d["folders"] == ["s1", "s1/web"], "nested folders, no triage folders: " + str(d["folders"])
        assert (d["permission_sets"], d["standard_groups"], d["alm"], d["key_pattern"]) == (["dev"], ["sonar-users"], ["gh"], r"^[a-z]+:\S+$"), d
        assert "_cleanup" not in build_issue_form(d)

        # SQ-30: files OpenTofu would silently skip
        for f in ("s1/a_b.yaml", "s1/_defaults.yml", "s1/web/a_d.yaml", "s1/web/_application.yml", "s1/_portfolio.yml", ".gitkeep"):
            Path(projects, f).write_text("")
        (config / "quality_gates/g.yaml").write_text("")
        assert unread(config) == []
        for f in ("s1/a_c.yml", "s1/_team.yml", "a_e.yaml"):
            Path(projects, f).write_text("")
        (config / "quality_gates/h.yml").write_text("")
        assert unread(config) == [*(projects / f for f in ("a_e.yaml", "s1/_team.yml", "s1/a_c.yml")), config / "quality_gates/h.yml"], unread(config)

    schemas = build_schemas(d)
    project = schemas["project.schema.json"]
    multi: Json = {"key": "a:b", "name": "B", "multi_settings": {"sonar.exclusions": ["**/gen/**", "**/*.min.js"]},
             "field_settings": {"sonar.issue.ignore.multicriteria": [{"ruleKey": "java:S1", "resourceKey": "**/legacy/**"}]}}
    assert valid(project, multi), "multi-value and field-set settings"
    assert not valid(project, multi | {"multi_settings": {"sonar.exclusions": "**/gen/**"}}), "a list, not a string"
    assert not valid(project, multi | {"field_settings": {"other.key": [{"a": "b"}]}}), "sonar.* keys only"
    assert valid(schemas["folder_defaults.schema.json"], {"multi_settings": {"sonar.exclusions": ["x"]}}), "folder defaults too"
    assert not valid(schemas["folder_defaults.schema.json"], {"name": "X"}), "a name is the project's own"
    assert valid(schemas["folder_application.schema.json"], {"key": "web", "name": "Web"})
    assert not valid(schemas["folder_application.schema.json"], {"key": "web", "name": "Web", "projects": ["a:b"]}), "its projects are the folder's"
    assert not valid(schemas["folder_portfolio.schema.json"], {"key": "dept", "name": "Dept"}), "a portfolio needs a description"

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
