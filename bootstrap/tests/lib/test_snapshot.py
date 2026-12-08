from sonar_iac_bootstrap.lib.snapshot import project_period, split_settings


def test_project_period() -> None:
    own = {"new_code_period": {"inherited": False, "type": "NUMBER_OF_DAYS", "value": "9"}}
    assert project_period(own) == own["new_code_period"]
    on_main = {"new_code_period": {"inherited": True, "type": "PREVIOUS_VERSION"}, "branches": [{"name": "trunk", "isMain": True}],
               "branch_new_code_periods": [{"branchKey": "rc", "type": "NUMBER_OF_DAYS", "value": "1"},
                                           {"branchKey": "trunk", "type": "NUMBER_OF_DAYS", "value": "90"}]}
    assert project_period(on_main) == {"branchKey": "trunk", "type": "NUMBER_OF_DAYS", "value": "90"}, "26.11: stored on the main branch"
    assert project_period({"new_code_period": {"inherited": True}, "branches": [{"name": "main", "isMain": True}]}) is None
    assert project_period({}) is None


def test_split_settings() -> None:
    got = split_settings([{"key": "a", "value": "1"}, {"key": "b", "values": ["x", "y"]},
                          {"key": "c", "fieldValues": [{"ruleKey": "r", "resourceKey": "**"}]}, {"key": "d"}])
    assert got == ({"settings": {"a": "1"}, "multi_settings": {"b": ["x", "y"]},
                    "field_settings": {"c": [{"ruleKey": "r", "resourceKey": "**"}]}}, ["d"]), got
