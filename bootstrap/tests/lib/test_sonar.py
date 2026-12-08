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
