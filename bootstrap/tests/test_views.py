from pathlib import Path

import pytest
import requests

from bootstrap.tests.fakes import FakeApi, fail, instance
from sonar_iac_bootstrap import views
from sonar_iac_bootstrap.write import Output


def test_an_edition_without_portfolios_and_applications_has_none(tmp_path: Path) -> None:
    api: FakeApi = instance()
    assert views.portfolios(api, Output(tmp_path, "test"), views.find_portfolios(api)) == {}
    assert views.applications(api, Output(tmp_path, "test"), views.find_applications(api)) == {}


def test_portfolios_and_applications(tmp_path: Path) -> None:
    api = instance(portfolios=True)
    out = Output(tmp_path, "test")
    assert views.portfolios(api, out, views.find_portfolios(api)) == {"pf": {"name": "P", "description": "", "visibility": "private", "selection_mode": "MANUAL", "projects": ["acme:billing"]}}
    assert out.left["sub-portfolios"] == ["pf: S"]
    assert views.applications(api, Output(tmp_path, "test"), views.find_applications(api)) == {"app": {"name": "A", "description": "", "visibility": "private", "tags": [], "projects": ["acme:billing"]}}


def test_a_team_portfolio_is_not_exported(tmp_path: Path) -> None:
    team = tmp_path / "teams" / "alpha" / "data"
    team.mkdir(parents=True)
    (team / "outputs.tf").write_text("")
    api = instance(portfolios=True)
    api.routes["components/search"] = {"components": [{"key": "team-alpha"}, {"key": "pf"}], "paging": {"total": 2}}
    assert list(views.portfolios(api, Output(tmp_path, "test"), views.find_portfolios(api))) == ["pf"]


def test_a_portfolio_whose_projects_are_plain_keys(tmp_path: Path) -> None:
    api = instance(portfolios=True)
    api.routes["views/show"] = {"name": "P", "selectionMode": "MANUAL", "selectedProjects": ["web", "acme:billing"]}
    assert views.portfolios(api, Output(tmp_path, "test"), views.find_portfolios(api))["pf"]["projects"] == ["acme:billing", "web"]


def test_a_refused_search_is_not_an_empty_instance() -> None:
    api = instance()
    api.routes["components/search"] = fail(403)
    with pytest.raises(requests.HTTPError):
        views.find_applications(api)
