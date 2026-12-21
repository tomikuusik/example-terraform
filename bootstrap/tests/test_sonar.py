import pytest
import requests

from bootstrap.tests.fakes import FakeApi, fail
from sonar_iac_bootstrap.sonar import ReadOnlySession, Sonar


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH", "post"])
def test_the_session_refuses_everything_but_get(method: str) -> None:
    with pytest.raises(PermissionError, match="read-only"):
        ReadOnlySession().request(method, "http://localhost/api/x")


def test_the_client_has_no_way_to_write() -> None:
    sonar = Sonar("http://localhost:1", "t")
    with pytest.raises(PermissionError):
        sonar.session.post("http://localhost:1/api/x")


def test_get_or_none_hides_only_400_403_404() -> None:
    api = FakeApi({"a": fail(404), "b": fail(500)})
    assert api.get_or_none("a") is None
    with pytest.raises(requests.HTTPError):
        api.get_or_none("b")


def test_pages_reads_every_page() -> None:
    api = FakeApi({"x": lambda **p: {"items": [p["p"]] * (2 if p["p"] < 3 else 1), "paging": {"total": 5}}})
    assert api.pages("x", "items", ps=2) == [1, 1, 2, 2, 3]


def test_from_env_needs_host_and_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SONAR_TOKEN", raising=False)
    with pytest.raises(SystemExit, match="SONAR_TOKEN"):
        Sonar.from_env()
