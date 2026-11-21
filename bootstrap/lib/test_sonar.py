import contextlib
import io

from requests.adapters import HTTPAdapter

from bootstrap.lib.sonar import ReadOnlySession, Sonar, progress


def main() -> None:
    session = ReadOnlySession()
    for method in ("POST", "PUT", "PATCH", "DELETE", "post"):
        try:
            session.request(method, "http://127.0.0.1:9/never-sent")
            raise AssertionError(f"{method} was not refused")
        except PermissionError:
            pass
    sonar = Sonar("http://127.0.0.1:9", "t")
    assert isinstance(sonar.session, ReadOnlySession)
    for scheme in ("http://", "https://"):  # SQ-37: transient errors are retried
        adapter = sonar.session.get_adapter(scheme + "x")
        assert isinstance(adapter, HTTPAdapter)
        retry = adapter.max_retries
        assert retry.total == 5 and set(retry.status_forcelist or []) == {429, 502, 503, 504}, retry
    err = io.StringIO()
    with contextlib.redirect_stderr(err):  # not a terminal: one line per 10%
        assert list(progress([1, 2, 3], "x")) == [1, 2, 3] and list(progress(iter([]), "x", 0)) == []
    assert err.getvalue() == "  x 1/3\n  x 2/3\n  x 3/3\n", err.getvalue()


if __name__ == "__main__":
    main()
