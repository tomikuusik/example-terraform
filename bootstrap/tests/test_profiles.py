from pathlib import Path

import pytest

from bootstrap.tests.fakes import FakeApi, instance
from sonar_iac_bootstrap import profiles
from sonar_iac_bootstrap.sonar import Json
from sonar_iac_bootstrap.write import Output


def read(api: FakeApi) -> Json:
    return profiles.quality_profiles(api, Output(Path(), "test"), profiles.find_quality_profiles(api))


def test_a_profile_holds_what_differs_from_its_parent() -> None:
    assert read(instance()) == {"java": {"Team Java": {
        "is_default": False, "built_in_parent": "Sonar way", "editors": {"groups": ["g"]},
        "activate": {"java:S100": {"severity": "MAJOR", "params": {"format": "x"}}},
        "deactivate": ["java:S101"]}}}


def test_a_rule_without_an_activation_stops_the_run() -> None:
    api = instance()
    api.routes["rules/show"] = {"actives": []}
    with pytest.raises(SystemExit, match="refusing to drop"):
        read(api)


def rule(severity: str, inherit: str = "NONE", default: str = "MINOR", **params: str) -> dict[str, object]:
    return {"severity": severity, "params": params, "inherit": inherit, "default_severity": default, "default_params": {"max": "3"} if params else {}}


def test_a_rule_at_its_defaults_has_no_severity_and_no_params() -> None:
    own = {"java:S1": rule("MINOR", max="3"), "java:S2": rule("MINOR", "INHERITED"), "java:S3": rule("BLOCKER")}
    assert profiles.rule_changes(own, {"java:S2": rule("MINOR"), "java:S4": rule("MINOR")}) == {
        "activate": {"java:S1": {}, "java:S3": {"severity": "BLOCKER"}}, "deactivate": ["java:S4"]}


def test_an_override_back_to_the_default_is_written_when_the_parent_differs() -> None:
    """Without the severity SonarQube would activate the rule at the parent's BLOCKER, and at the parent's max."""
    own = {"java:S1": rule("MINOR", "OVERRIDES", max="3")}
    parent = {"java:S1": rule("BLOCKER", max="9")}
    assert profiles.rule_changes(own, parent) == {"activate": {"java:S1": {"severity": "MINOR", "params": {"max": "3"}}}}


def test_a_profile_without_its_parent_is_reported() -> None:
    """Without the parent in the data, a later import of it applies the rules of the child again."""
    api, out = instance(), Output(Path(), "test")
    api.routes["qualityprofiles/search"] = {"profiles": [
        {"key": "p-way", "name": "Base", "language": "java", "isBuiltIn": False, "isDefault": True},
        {"key": "p-team", "name": "Team Java", "language": "java", "isBuiltIn": False, "isDefault": False, "parentKey": "p-way", "parentName": "Base"}]}
    found = profiles.find_quality_profiles(api)
    profiles.quality_profiles(api, out, found)
    assert out.left == {}
    profiles.quality_profiles(api, out, {"java/Team Java": found["java/Team Java"]})
    assert out.left == {"quality profile whose parent must be in the data too": ["java/Team Java: java/Base"]}


def test_a_prioritized_rule_is_reported() -> None:
    """The provider cannot set the priority, and SonarQube drops it when the rule is activated again."""
    api, out = instance(), Output(Path(), "test")
    api.routes["rules/show"]["actives"][0]["prioritizedRule"] = True
    profiles.quality_profiles(api, out, profiles.find_quality_profiles(api))
    assert out.left == {"rule whose priority the first apply removes": ["java/Team Java: java:S100"]}
