from pathlib import Path

from sonar_iac_bootstrap import platform
from sonar_iac_bootstrap.write import Output
from tests.fakes import fail, instance


def test_gates_skip_built_in_and_map_conditions(tmp_path: Path) -> None:
    api = instance()
    assert platform.quality_gates(api, Output(tmp_path, "test"), platform.find_quality_gates(api)) == {"Strict": {"is_default": False, "conditions": {"new_coverage": {"op": "LT", "threshold": "80"}}}}


def test_templates_keep_the_six_permissions_and_report_the_rest(tmp_path: Path) -> None:
    out = Output(tmp_path, "test")
    api = instance()
    assert platform.permission_templates(api, out, platform.find_permission_templates(api)) == {
        "Default template": {"description": "d", "default": True, "groups": {"sonar-users": ["codeviewer", "user"]}},
        "Acme": {"project_key_pattern": "acme:.*"}}
    assert sorted(out.left["permission template grants"]) == [
        "Default template: group Anyone", "Default template: group sonar-users gets architectureadmin", "Default template: project creator gets admin", "Default template: user bob"]


def test_settings(tmp_path: Path) -> None:
    out = Output(tmp_path, "test")
    assert platform.settings(instance(), out) == {
        "settings": {"sonar.a": {"value": "1"}, "sonar.b": {"values": ["x"]}, "sonar.c": {"field_values": [{"k": "v"}]}},
        "secured_settings": ["sonar.x.secured"], "new_code_period": {"type": "NUMBER_OF_DAYS", "value": "30"}}
    assert out.left["settings"] == ["other.e: not a sonar. or provisioning. key", "sonar.multi-quality-mode.enabled: only settable through API v2"]


def test_no_new_code_period_is_null(tmp_path: Path) -> None:
    api = instance()
    api.routes["new_code_periods/show"] = fail(404)
    assert platform.settings(api, Output(tmp_path, "test"))["new_code_period"] is None


def test_a_setting_that_differs_per_environment_stays_out_of_the_shared_data(tmp_path: Path) -> None:
    out = Output(tmp_path, "test")
    assert "sonar.auth.saml.loginUrl" not in platform.settings(instance(), out)["settings"]
    assert out.left["settings of one environment"] == ["sonar.auth.saml.loginUrl: set it in environments/<env>/locals.tf"]
