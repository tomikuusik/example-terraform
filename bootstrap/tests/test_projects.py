import pytest
import requests

from bootstrap.tests.fakes import fail, instance
from sonar_iac_bootstrap import projects


def test_a_project_with_everything() -> None:
    api = instance()
    notes: list[tuple[str, str]] = []
    raw = projects.read_project(api, "acme:billing")
    assert raw is not None
    data = projects.project_file(raw, {"alpha"}, {"Sonar way"}, lambda kind, text: notes.append((kind, text)))
    assert data == {"key": "acme:billing", "name": "Billing", "visibility": "public", "tags": ["java"], "gate": "Strict",
                    "profiles": {"java": "Team Java"}, "alm": "gh", "repo": "acme/billing", "monorepo": True}
    assert notes == []


def test_defaults_and_unbound_projects_leave_everything_out() -> None:
    raw = projects.read_project(instance(), "acme:ledger")
    assert raw is not None
    assert projects.project_file(raw, {"alpha"}, {"Sonar way"}, lambda kind, text: None) == {"key": "acme:ledger", "name": "Ledger"}


def test_what_cannot_be_held_is_reported() -> None:
    notes: list[str] = []
    raw = {"component": {"key": "k", "name": "K"}, "gate": {"name": "Gate 5/C", "default": False},
           "profiles": [{"name": "P/1", "language": "java", "isDefault": False, "isBuiltIn": False},
                        {"name": "Sonar way", "language": "js", "isDefault": False, "isBuiltIn": True}],
           "binding": {"alm": "gitlab", "key": "gl", "repository": "x/y"}}
    assert projects.project_file(raw, {"t"}, set(), lambda kind, text: notes.append(kind)) == {"key": "k", "name": "K"}
    assert notes == ["gate with / in its name", "profile with / in its name", "built-in profile assigned", "binding that is not GitHub"]


def test_only_values_the_schema_accepts_reach_the_file() -> None:
    raw = {"component": {"key": "k", "name": "K", "tags": ["java", "team-alpha", "team-unassigned", "team-other", "Bad Tag"]},
           "gate": {"name": "Sonar way", "default": True}, "profiles": [],
           "binding": {"alm": "github", "key": "gh", "repository": "just-a-name"}}
    notes: list[tuple[str, str]] = []
    data = projects.project_file(raw, {"alpha", "unassigned"}, set(), lambda kind, text: notes.append((kind, text)))
    assert data == {"key": "k", "name": "K", "tags": ["java", "team-other"]}
    assert notes == [("tag the data cannot hold", "k: Bad Tag"), ("binding without <organization>/<repository>", "k: just-a-name")]


def test_a_summary_comment_that_is_off_is_kept() -> None:
    raw = {"component": {"key": "k", "name": "K"}, "gate": {"name": "Sonar way", "default": True}, "profiles": [],
           "binding": {"alm": "github", "key": "gh", "repository": "acme/k", "monorepo": False, "summaryCommentEnabled": False}}
    assert projects.project_file(raw, set(), set(), lambda kind, text: None) == {
        "key": "k", "name": "K", "alm": "gh", "repo": "acme/k", "summary_comment_enabled": False}


def test_a_built_in_gate_that_is_not_the_default_is_reported() -> None:
    raw = {"component": {"key": "k", "name": "K"}, "gate": {"name": "Sonar way", "default": False}, "profiles": [], "binding": None}
    notes: list[str] = []
    assert projects.project_file(raw, {"t"}, {"Sonar way"}, lambda kind, text: notes.append(kind)) == {"key": "k", "name": "K"}
    assert notes == ["built-in gate assigned"]


def test_a_failing_binding_is_an_error_not_no_binding() -> None:
    api = instance()
    api.routes["alm_settings/get_binding"] = fail(500, "boom")
    with pytest.raises(requests.HTTPError):
        projects.read_project(api, "acme:billing")


def test_an_unreadable_project_stops_the_run_with_every_key() -> None:
    api = instance()
    api.routes["components/show"] = lambda **p: fail(403) if p["component"] != "acme:billing" else {"component": {"key": "acme:billing", "name": "B", "tags": []}}
    with pytest.raises(SystemExit) as stopped:
        projects.read_projects(api, projects.project_keys(api))
    assert all(key in str(stopped.value) for key in ("acme:ledger", "a:b", "a_b")) and "acme:billing" not in str(stopped.value)
