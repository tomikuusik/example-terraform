from pathlib import Path

from bootstrap.tests.fakes import FakeApi, fail, instance
from sonar_iac_bootstrap import platform
from sonar_iac_bootstrap.write import Output


def test_gates_skip_built_in_and_map_conditions() -> None:
    assert platform.quality_gates(instance()) == {"Strict": {"is_default": False, "conditions": {"new_coverage": {"op": "LT", "threshold": "80"}}}}


def test_profiles_hold_parent_default_and_editors_but_no_rules() -> None:
    api = instance()
    assert platform.quality_profiles(api) == {"java": {"Team Java": {"is_default": False, "parent": "Sonar way", "editors": {"groups": ["g"]}}}}
    assert not [path for path in api.requested if path.startswith("rules/")]


def test_templates_keep_the_six_permissions_and_report_the_rest(tmp_path: Path) -> None:
    out = Output(tmp_path)
    assert platform.permission_templates(instance(), out) == {
        "Default template": {"description": "d", "default": True, "groups": {"sonar-users": ["codeviewer", "user"]}},
        "Acme": {"project_key_pattern": "acme:.*"}}
    assert sorted(out.left["permission template grants"]) == ["Default template: group Anyone", "Default template: project creator gets admin", "Default template: user bob"]


def test_settings(tmp_path: Path) -> None:
    out = Output(tmp_path)
    assert platform.settings(instance(), out) == {
        "settings": {"sonar.a": {"value": "1"}, "sonar.b": {"values": ["x"]}, "sonar.c": {"field_values": [{"k": "v"}]}},
        "secured_settings": ["sonar.x.secured"], "new_code_period": {"type": "NUMBER_OF_DAYS", "value": "30"}}
    assert out.left["settings"] == ["other.e: not a sonar. or provisioning. key", "sonar.multi-quality-mode.enabled: only settable through API v2"]


def test_no_new_code_period_is_null(tmp_path: Path) -> None:
    api = instance()
    api.routes["new_code_periods/show"] = fail(404)
    assert platform.settings(api, Output(tmp_path))["new_code_period"] is None


def test_an_edition_without_portfolios_and_applications_has_none(tmp_path: Path) -> None:
    api: FakeApi = instance()
    assert platform.portfolios(api, Output(tmp_path)) == {}
    assert platform.applications(api) == {}


def test_portfolios_and_applications(tmp_path: Path) -> None:
    api = instance(portfolios=True)
    out = Output(tmp_path)
    assert platform.portfolios(api, out) == {"pf": {"name": "P", "description": "", "visibility": "private", "selection_mode": "MANUAL", "projects": ["acme:billing"]}}
    assert out.left["sub-portfolios"] == ["pf: S"]
    assert platform.applications(api) == {"app": {"name": "A", "description": "", "visibility": "private", "tags": [], "projects": ["acme:billing"]}}


def test_a_setting_that_differs_per_environment_stays_out_of_the_shared_data(tmp_path: Path) -> None:
    out = Output(tmp_path)
    assert "sonar.auth.saml.loginUrl" not in platform.settings(instance(), out)["settings"]
    assert out.left["settings of one environment"] == ["sonar.auth.saml.loginUrl: set it in environments/<env>/platform/main.tf"]


def test_a_team_portfolio_is_not_exported(tmp_path: Path) -> None:
    team = tmp_path / "data" / "projects" / "alpha"
    team.mkdir(parents=True)
    (team / "outputs.tf").write_text("")
    api = instance(portfolios=True)
    api.routes["components/search"] = {"components": [{"key": "team-alpha"}, {"key": "pf"}], "paging": {"total": 2}}
    assert list(platform.portfolios(api, Output(tmp_path))) == ["pf"]


def test_a_portfolio_whose_projects_are_plain_keys(tmp_path: Path) -> None:
    api = instance(portfolios=True)
    api.routes["views/show"] = {"name": "P", "selectionMode": "MANUAL", "selectedProjects": ["web", "acme:billing"]}
    assert platform.portfolios(api, Output(tmp_path))["pf"]["projects"] == ["acme:billing", "web"]


def test_adopt_lists_what_exists() -> None:
    found, views = platform.adopt(instance(portfolios=True))
    assert found == {"quality_gates": ["Strict"], "quality_profiles": {"java/Team Java": "p-team"},
                     "permission_templates": {"Default template": "t1", "Acme": "t2"}}
    assert views == {"applications": ["app"], "portfolios": ["pf"]}
