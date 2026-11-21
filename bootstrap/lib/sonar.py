"""Read-only access to SonarQube, plus progress output for the long fetches."""

import os
import sys
from collections.abc import Iterable, Iterator, Sized
from pathlib import Path
from typing import Any, TypeVar

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from tools.lib.common import Json

T = TypeVar("T")
REPORTS = Path(".bootstrap/reports")  # every bootstrap report lands here (git-ignored)


def log(msg: str) -> None:
    """Progress/status on stderr, so stdout stays clean for results."""
    print(msg, file=sys.stderr, flush=True)


def progress(items: Iterable[T], label: str, total: int | None = None) -> Iterator[T]:
    """Yield items and show `label i/total` on stderr: one updating line on a terminal, a line
    per 10% otherwise (CI logs). Counts after each item is processed."""
    if total is None:
        assert isinstance(items, Sized), "pass total= for an iterator"
        total = len(items)
    tty, every = sys.stderr.isatty(), max(1, total // 10)
    for i, item in enumerate(items, 1):
        yield item
        if tty:
            print(f"\r  {label} {i}/{total}", end="\n" if i == total else "", file=sys.stderr, flush=True)
        elif i % every == 0 or i == total:
            log(f"  {label} {i}/{total}")


class ReadOnlySession(requests.Session):
    """requests.Session that refuses every method but GET / HEAD: the tools never write to
    SonarQube or GitHub, and this makes that a guarantee instead of a convention."""

    def request(self, method: str | bytes, url: str | bytes, *args: Any, **kwargs: Any) -> requests.Response:
        if method.upper() not in ("GET", "HEAD"):
            raise PermissionError(f"read-only: refusing {method!s} {url!s}")
        return super().request(method, url, *args, **kwargs)


class Sonar:
    """Read-only SonarQube Web API client (token auth). get() returns parsed JSON."""

    def __init__(self, host: str, token: str, timeout: int = 60):
        self.host = host.rstrip("/")
        self.session = ReadOnlySession()
        # ~27,000 GETs on a large instance, written only at the end: one 502 / 429 / timeout must not lose the run.
        retry = Retry(total=5, backoff_factor=1, status_forcelist=[429, 502, 503, 504])
        self.session.mount("http://", HTTPAdapter(max_retries=retry))
        self.session.mount("https://", HTTPAdapter(max_retries=retry))
        self.session.auth = (token, "")
        self.timeout = timeout

    @classmethod
    def from_env(cls, host: str | None = None) -> "Sonar":
        """SONAR_HOST / SONAR_TOKEN from the environment (mise loads them from .mise.local.toml)."""
        missing = [k for k in ("SONAR_HOST", "SONAR_TOKEN") if not os.environ.get(k) and not (k == "SONAR_HOST" and host)]
        if missing:
            raise SystemExit(f"{', '.join(missing)} not set - define it in .mise.local.toml (see .mise.local.toml.example) and run via mise")
        return cls(host or os.environ["SONAR_HOST"], os.environ["SONAR_TOKEN"])

    def get(self, path: str, **params: Any) -> Json:
        r = self.session.get(f"{self.host}/api/{path}", params=params, timeout=self.timeout)
        r.raise_for_status()
        data: Json = r.json()
        return data

    def get_or_none(self, path: str, **params: Any) -> Json | None:
        """None for 400/403/404 (e.g. 'not bound', feature missing in this edition)."""
        try:
            return self.get(path, **params)
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code in (400, 403, 404):
                return None
            raise

    def pages(self, path: str, key: str, ps: int = 500, **params: Any) -> list[Any]:
        """All items of a paginated endpoint (both 'paging' and top-level p/ps/total styles)."""
        items: list[Any] = []
        page = 1
        while True:
            d = self.get(path, p=page, ps=ps, **params)
            batch = d.get(key, [])
            items += batch
            total = d.get("paging", {}).get("total", d.get("total", len(items)))
            if not batch or len(items) >= total:
                return items
            page += 1
