"""Read-only SonarQube Web API client."""

import os
import sys
from typing import Any

import requests
import truststore
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

truststore.inject_into_ssl()

Json = dict[str, Any]


def log(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


class ReadOnlySession(requests.Session):
    """A session that refuses every method but GET and HEAD: the bootstrap never writes to SonarQube or GitHub."""

    def __init__(self) -> None:
        super().__init__()
        adapter = HTTPAdapter(max_retries=Retry(total=5, backoff_factor=1, status_forcelist=[429, 502, 503, 504]))
        self.mount("http://", adapter)
        self.mount("https://", adapter)

    def request(self, method: str | bytes, url: str | bytes, *args: Any, **kwargs: Any) -> requests.Response:
        if method.upper() not in ("GET", "HEAD"):
            raise PermissionError(f"read-only: refusing {method!s} {url!s}")
        return super().request(method, url, *args, **kwargs)


class Sonar:
    """The Web API with token authentication; get() returns parsed JSON."""

    def __init__(self, host: str, token: str, timeout: int = 60) -> None:
        self.host = host.rstrip("/")
        self.timeout = timeout
        self.session = ReadOnlySession()
        self.session.auth = (token, "")

    @classmethod
    def from_env(cls) -> "Sonar":
        host, token = os.environ.get("SONAR_HOST", ""), os.environ.get("SONAR_TOKEN", "")
        if not host or not token:
            raise SystemExit("SONAR_HOST and SONAR_TOKEN must be set: see .mise.local.toml.example and run through mise")
        return cls(host, token)

    def get(self, path: str, **params: Any) -> Json:
        response = self.session.get(f"{self.host}/api/{path}", params=params, timeout=self.timeout)
        response.raise_for_status()
        data: Json = response.json()
        return data

    def get_or_none(self, path: str, **params: Any) -> Json | None:
        """None for 400, 403 and 404: a feature this edition lacks, or an object the token cannot see."""
        try:
            return self.get(path, **params)
        except requests.HTTPError as error:
            if error.response is not None and error.response.status_code in (400, 403, 404):
                return None
            raise

    def pages(self, path: str, key: str, ps: int = 500, **params: Any) -> list[Any]:
        """Every item of a paginated endpoint, whether it reports `paging.total` or a top-level `total`."""
        items: list[Any] = []
        page = 1
        while True:
            data = self.get(path, p=page, ps=ps, **params)
            batch = data.get(key, [])
            items += batch
            total = data.get("paging", {}).get("total", data.get("total", len(items)))
            if not batch or len(items) >= total:
                return items
            page += 1
