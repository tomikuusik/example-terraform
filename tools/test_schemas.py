import tempfile
from pathlib import Path

import jsonschema

from tools.lib.common import Json
from tools.schemas import build_issue_form, build_schemas, collect


def valid(schema: Json, data: Json) -> bool:
    return not list(jsonschema.Draft7Validator(schema).iter_errors(data))


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        config, projects = Path(tmp, "config"), Path(tmp, "projects")
        for folder in (config / "quality_profiles", config / "quality_gates", config / "alm", config / "applications", projects / "s1", projects / "_cleanup"):
            folder.mkdir(parents=True)
        (config / "conventions.yaml").write_text("{}\n")
        d = collect(config, projects)
        assert d["teams"] == ["s1"], d["teams"]
        assert "_cleanup" not in build_issue_form(d)

    schemas = build_schemas(d)
    project, instance = schemas["project.schema.json"], schemas["instance.schema.json"]
    multi: Json = {"key": "a:b", "name": "B", "multi_settings": {"sonar.exclusions": ["**/gen/**", "**/*.min.js"]},
             "field_settings": {"sonar.issue.ignore.multicriteria": [{"ruleKey": "java:S1", "resourceKey": "**/legacy/**"}]}}
    assert valid(project, multi), "multi-value and field-set settings"
    assert not valid(project, multi | {"multi_settings": {"sonar.exclusions": "**/gen/**"}}), "a list, not a string"
    assert not valid(project, multi | {"field_settings": {"other.key": [{"a": "b"}]}}), "sonar.* keys only"
    assert valid(instance, {"multi_settings": {"sonar.global.exclusions": ["x"]}})
    assert valid(schemas["team.schema.json"], {"multi_settings": {"sonar.exclusions": ["x"]}}), "team defaults too"

    # Managed in the UI / by the deployment, not in data files.
    profile, gate = schemas["quality_profile.schema.json"], schemas["quality_gate.schema.json"]
    base = {"name": "P", "language": "java", "is_default": False}
    assert valid(profile, base | {"parent": "Sonar way", "editors": {"groups": ["g"]}})
    assert valid(profile, base | {"language": "terraform"}), "any language the instance has"
    assert not valid(profile, base | {"rules": {"activate": {"java:S1": {}}}}), "profile rules are tuned in the UI"
    assert not valid(gate, {"name": "G", "is_default": False, "editors": {"groups": ["g"]}}), "no gate editors"
    assert not valid(instance, {"plugins": ["x"]}), "plugins belong to the deployment"
    assert "rule.schema.json" not in schemas, "custom rules are made in the UI"

    # Values the SonarQube API (26.11) or the provider cannot handle: they would fail the apply.
    conventions = schemas["conventions.schema.json"]
    assert valid(conventions, {"permission_sets": {"dev": ["user", "scan"]}, "standard_groups": {}, "standard_tags": []})
    assert not valid(conventions, {"permission_sets": {"a": ["admin", "architectureadmin"]}, "standard_groups": {}, "standard_tags": []}), "never granted"
    login = project["properties"]["user_roles"]["propertyNames"]
    assert jsonschema.Draft7Validator(login).is_valid("ci-bot") and not jsonschema.Draft7Validator(login).is_valid("User.Mixed"), "provider bug"
    assert valid(instance, {"settings": {"sonar.a": "1"}}) and not valid(instance, {"settings": {"sonar.multi-quality-mode.enabled": "true"}}), "API v2 only"


if __name__ == "__main__":
    main()
