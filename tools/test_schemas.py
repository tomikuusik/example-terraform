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


if __name__ == "__main__":
    main()
