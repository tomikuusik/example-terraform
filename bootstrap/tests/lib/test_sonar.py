import pytest
from requests.adapters import HTTPAdapter
from sonar_iac_bootstrap.lib.sonar import ReadOnlySession, Sonar, progress


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE", "post"])
def test_a_session_refuses_every_write(method: str) -> None:
    with pytest.raises(PermissionError):
        ReadOnlySession().request(method, "http://127.0.0.1:9/never-sent")


def test_sonar_is_read_only_and_retries() -> None:
    sonar = Sonar("http://127.0.0.1:9", "t")
    assert isinstance(sonar.session, ReadOnlySession)
    for scheme in ("http://", "https://"):
        adapter = sonar.session.get_adapter(scheme + "x")
        assert isinstance(adapter, HTTPAdapter)
        retry = adapter.max_retries
        assert retry.total == 5 and set(retry.status_forcelist or []) == {429, 502, 503, 504}, retry


def test_progress(capsys: pytest.CaptureFixture[str]) -> None:
    assert list(progress([1, 2, 3], "x")) == [1, 2, 3] and list(progress(iter([]), "x", 0)) == []
    assert capsys.readouterr().err == "  x 1/3\n  x 2/3\n  x 3/3\n"


def test_connection_per_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("SONAR_HOST", "SONAR_TOKEN", "SONAR_HOST_MY_TEST", "SONAR_TOKEN_MY_TEST"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(SystemExit, match="SONAR_HOST_MY_TEST or SONAR_HOST, SONAR_TOKEN_MY_TEST or SONAR_TOKEN not set"):
        Sonar.from_env("my-test")
    monkeypatch.setenv("SONAR_HOST", "https://main/")
    monkeypatch.setenv("SONAR_TOKEN", "main-token")
    assert (Sonar.from_env("my-test").host, Sonar.from_env("my-test").session.auth) == ("https://main", ("main-token", "")), "the plain variables serve any environment"
    monkeypatch.setenv("SONAR_HOST_MY_TEST", "https://test")
    monkeypatch.setenv("SONAR_TOKEN_MY_TEST", "test-token")
    assert (Sonar.from_env("my-test").host, Sonar.from_env("my-test").session.auth) == ("https://test", ("test-token", "")), "its own variables win"
    assert Sonar.from_env("main").host == "https://main" and Sonar.from_env("my-test", "https://flag").host == "https://flag"
