"""Read-only access to SonarQube, plus progress output for the long fetches."""

import os
import re
import sys
from collections.abc import Iterable, Iterator, Sized
from typing import Any, TypeVar

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from sonar_iac.common import Json

T = TypeVar("T")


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


def suffix(env: str) -> str:
    """An environment's name as the end of a variable name: test -> TEST, my-env -> MY_ENV."""
    return re.sub(r"[^A-Za-z0-9]", "_", env).upper()


def connection_variable(name: str, env: str) -> str:
    """The value of <name>_<ENV>, else of <name>; "" when neither is set."""
    return os.environ.get(f"{name}_{suffix(env)}") or os.environ.get(name, "")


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
        retry = Retry(total=5, backoff_factor=1, status_forcelist=[429, 502, 503, 504])
        self.session.mount("http://", HTTPAdapter(max_retries=retry))
        self.session.mount("https://", HTTPAdapter(max_retries=retry))
        self.session.auth = (token, "")
        self.timeout = timeout

    @classmethod
    def from_env(cls, env: str, host: str | None = None) -> "Sonar":
        """The instance of an environment: SONAR_HOST_<ENV> / SONAR_TOKEN_<ENV> (the name in upper case, - as _), else
        SONAR_HOST / SONAR_TOKEN (mise loads them from .mise.local.toml; a GitHub Environment sets the plain ones)."""
        found = {k: connection_variable(k, env) for k in ("SONAR_HOST", "SONAR_TOKEN")}
        missing = [k for k, v in found.items() if not v and not (k == "SONAR_HOST" and host)]
        if missing:
            names = ", ".join(f"{k}_{suffix(env)} or {k}" for k in missing)
            raise SystemExit(f"{names} not set - define it in .mise.local.toml (see .mise.local.toml.example) and run via mise")
        return cls(host or found["SONAR_HOST"], found["SONAR_TOKEN"])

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
