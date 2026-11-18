"""Helpers shared by the scripts in tools/ (`from tools.lib.common import ...`).
No script-specific logic here."""

import contextlib
import io
import os
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml


REPORTS = Path(".bootstrap/reports")  # every tool's report lands here (git-ignored)
RUN_STAMP = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")


def keep_history(path: Path) -> Path:
    """Copy a just-written report to <its folder>/history/<run time>/: the reports are
    overwritten on every run, the history keeps each run for a later audit."""
    dest = Path(path).parent / "history" / RUN_STAMP
    dest.mkdir(parents=True, exist_ok=True)
    return Path(shutil.copy2(path, dest / Path(path).name))


def log(msg: str) -> None:
    """Progress/status on stderr, so stdout stays clean for results."""
    print(msg, file=sys.stderr, flush=True)


def progress(items, label: str, total: int | None = None):
    """Yield items and show `label i/total` on stderr: one updating line on a terminal, a line
    per 10% otherwise (CI logs). Counts after each item is processed."""
    total = len(items) if total is None else total
    tty, every = sys.stderr.isatty(), max(1, total // 10)
    for i, item in enumerate(items, 1):
        yield item
        if tty:
            print(f"\r  {label} {i}/{total}", end="\n" if i == total else "", file=sys.stderr, flush=True)
        elif i % every == 0 or i == total:
            log(f"  {label} {i}/{total}")


def load_yaml(path: Path):
    return yaml.safe_load(Path(path).read_text()) or {}


def dump_yaml(data, schema: str | None = None, header: str = "") -> str:
    """YAML text with an optional header and a yaml-language-server schema line."""
    schema_line = f"# yaml-language-server: $schema={schema}\n" if schema else ""
    return header + schema_line + yaml.safe_dump(data, sort_keys=False, allow_unicode=True)


class ReadOnlySession(requests.Session):
    """requests.Session that refuses every method but GET / HEAD: the tools never write to
    SonarQube or GitHub, and this makes that a guarantee instead of a convention."""

    def request(self, method, url, *args, **kwargs):
        if method.upper() not in ("GET", "HEAD"):
            raise PermissionError(f"read-only: refusing {method} {url}")
        return super().request(method, url, *args, **kwargs)


class Sonar:
    """Read-only SonarQube Web API client (token auth). get() returns parsed JSON."""

    def __init__(self, host: str, token: str, timeout: int = 60):
        self.host = host.rstrip("/")
        self.session = ReadOnlySession()
        self.session.auth = (token, "")
        self.timeout = timeout

    @classmethod
    def from_env(cls, host: str | None = None) -> "Sonar":
        """SONAR_HOST / SONAR_TOKEN from the environment (mise loads them from .mise.local.toml)."""
        missing = [k for k in ("SONAR_HOST", "SONAR_TOKEN") if not os.environ.get(k) and not (k == "SONAR_HOST" and host)]
        if missing:
            raise SystemExit(f"{', '.join(missing)} not set - define it in .mise.local.toml (see .mise.local.toml.example) and run via mise")
        return cls(host or os.environ["SONAR_HOST"], os.environ["SONAR_TOKEN"])

    def get(self, path: str, **params) -> dict:
        r = self.session.get(f"{self.host}/api/{path}", params=params, timeout=self.timeout)
        r.raise_for_status()
        return r.json()

    def get_or_none(self, path: str, **params) -> dict | None:
        """None for 400/403/404 (e.g. 'not bound', feature missing in this edition)."""
        try:
            return self.get(path, **params)
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code in (400, 403, 404):
                return None
            raise

    def pages(self, path: str, key: str, ps: int = 500, **params) -> list:
        """All items of a paginated endpoint (both 'paging' and top-level p/ps/total styles)."""
        items, page = [], 1
        while True:
            d = self.get(path, p=page, ps=ps, **params)
            batch = d.get(key, [])
            items += batch
            total = d.get("paging", {}).get("total", d.get("total", len(items)))
            if not batch or len(items) >= total:
                return items
            page += 1


def self_test() -> None:
    session = ReadOnlySession()
    for method in ("POST", "PUT", "PATCH", "DELETE", "post"):
        try:
            session.request(method, "http://127.0.0.1:9/never-sent")
            raise AssertionError(f"{method} was not refused")
        except PermissionError:
            pass
    assert isinstance(Sonar("http://127.0.0.1:9", "t").session, ReadOnlySession)
    err = io.StringIO()
    with contextlib.redirect_stderr(err):  # not a terminal: one line per 10%
        assert list(progress([1, 2, 3], "x")) == [1, 2, 3] and list(progress(iter([]), "x", 0)) == []
    assert err.getvalue() == "  x 1/3\n  x 2/3\n  x 3/3\n", err.getvalue()
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp, "r.md")
        report.write_text("x")
        assert keep_history(report).read_text() == "x" and keep_history(report).parent.parent.name == "history"
    print("self-test ok")


if __name__ == "__main__":
    self_test()
