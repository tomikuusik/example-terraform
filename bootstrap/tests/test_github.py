"""GitHub is a local server with two pages of fake repositories."""

import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest

from sonar_iac_bootstrap import github
from sonar_iac_bootstrap.sonar import Json, ReadOnlySession
from sonar_iac_bootstrap.write import Output

REPOSITORIES: dict[str, dict[str, Any]] = {
    "Acme/Billing": {"service_id": "42", "sof_code": None, "languages": ["go", "java"]},
    "acme/ledger": {"service_id": ["1", "2"]},
    "other/pay": {"service_id": "7"},
}


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    busy = ["/page2"]

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path in busy:  # once: the client must ask again
                busy.remove(self.path)
                self.send_response(503)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            pages = {"/orgs/acme/properties/values?per_page=100": ["Acme/Billing"], "/orgs/astray/properties/values?per_page=100": ["other/pay"], "/page2": ["acme/ledger"]}
            names = pages.get(self.path) if self.headers["Authorization"] == "Bearer s3cret" else None
            self.send_response(200 if names else 404)
            if self.path != "/page2":
                here = f"127.0.0.1:{self.server.server_port}"  # type: ignore[attr-defined]
                self.send_header("Link", f'<http://{here}{"@localhost" if "astray" in self.path else ""}/page2>; rel="next"')
            self.end_headers()
            self.wfile.write(json.dumps([{"repository_id": 1, "repository_name": name.split("/")[1], "repository_full_name": name,
                                          "properties": [{"property_name": k, "value": v} for k, v in REPOSITORIES[name].items()]}
                                         for name in names] if names else {"message": "Not Found"}).encode())

        def log_message(self, format: str, *args: Any) -> None:
            pass

    http = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    (tmp_path / "netrc").write_text("machine 127.0.0.1 login someone password else\n")
    monkeypatch.setenv("NETRC", str(tmp_path / "netrc"))
    monkeypatch.setenv("GITHUB_API_URL", f"http://127.0.0.1:{http.server_port}/")
    monkeypatch.setenv("GITHUB_TOKEN", "s3cret\n")
    yield
    http.shutdown()
    http.server_close()


def test_every_property_of_every_page_is_kept_as_it_is(server: None) -> None:
    assert github.read_repositories(["acme"]) == {name: REPOSITORIES[name] for name in ("Acme/Billing", "acme/ledger")}


def test_an_organization_that_cannot_be_read_stops(server: None) -> None:
    with pytest.raises(SystemExit, match="404 for the custom properties of nope.*Not Found") as stopped:
        github.read_repositories(["acme", "nope"])
    assert "s3cret" not in str(stopped.value)


def test_the_token_goes_to_no_other_host(server: None) -> None:
    with pytest.raises(SystemExit, match="another host"):
        github.read_repositories(["astray"])


def test_github_is_read_with_the_session_that_refuses_to_write(monkeypatch: pytest.MonkeyPatch) -> None:
    def request(self: ReadOnlySession, method: str, url: str, **kwargs: Any) -> None:
        raise PermissionError(f"asked for {method}")

    monkeypatch.setenv("GITHUB_TOKEN", "s3cret")
    monkeypatch.setattr(ReadOnlySession, "request", request)
    with pytest.raises(PermissionError, match="asked for GET"):
        github.read_repositories(["acme"])


def test_github_needs_a_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    with pytest.raises(SystemExit, match="GITHUB_TOKEN"):
        github.read_repositories(["acme"])


@pytest.mark.parametrize(("key", "bound", "repository"), [
    ("anything", "ACME/billing", "Acme/Billing"),  # the binding decides, in any case
    ("other:pay", "acme/billing", "Acme/Billing"),
    ("other:pay", "acme/gone", None),  # a bound project never falls back to its key
    ("other:pay", "17 of gitlab", None),
    ("acme:BILLING", None, "Acme/Billing"),
    ("acme_billing", None, "Acme/Billing"),
    ("acme:nothing", None, None),
])
def test_the_repository_of_a_project(key: str, bound: str | None, repository: str | None) -> None:
    assert github.match({key: bound}, REPOSITORIES) == ({key: {"repository": repository}} if repository else {})


@pytest.mark.parametrize("key", ["acme:pay", "FOO_pay", "pay"])
def test_a_repository_of_the_same_name_is_a_candidate_only(key: str) -> None:
    assert github.match({key: None}, REPOSITORIES) == {key: {"candidates": ["other/pay"]}}


def test_candidates_are_sorted() -> None:
    assert github.match({"pay": None}, {"b/pay": {}, "a/pay": {}}) == {"pay": {"candidates": ["a/pay", "b/pay"]}}


@pytest.mark.parametrize(("value", "team"), [("42", "s42"), ("Svc-4", "ssvc-4"), ("4.2", None), ("n/a", None), ("-", None), ("4\n", None), ("", None), (None, None), (["1", "2"], None)])
def test_the_team_is_the_service_id(value: Any, team: str | None) -> None:
    assert github.team_of({"service_id": value}) == team


@pytest.mark.parametrize(("binding", "bound"), [
    (None, None),
    ({"alm": "github", "key": "gh", "repository": "acme/billing", "url": "https://api.github.com/"}, "acme/billing"),
    ({"alm": "github", "key": "gh", "repository": "acme/billing"}, "acme/billing"),
    ({"alm": "github", "key": "ghes", "repository": "acme/billing", "url": "https://ghe.example.com/api/v3"}, "acme/billing of ghes"),
    ({"alm": "gitlab", "key": "gl", "repository": "17"}, "17 of gl"),
    ({"alm": "azure", "key": "az"}, "None of az"),
])
def test_only_a_binding_to_the_github_that_is_read_names_a_repository(binding: Json | None, bound: str | None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_API_URL", raising=False)
    assert github.bound_to(binding) == bound


def test_projects_without_a_team_are_listed_with_the_reason(tmp_path: Path) -> None:
    out = Output(tmp_path, "test")
    held = tmp_path / "teams/alpha/data/generated/held.json"
    held.parent.mkdir(parents=True)
    held.write_text('{"key": "held"}')
    bindings = {"acme:billing": None, "acme:ledger": None, "FOO:pay": None, "x": None, "y": "acme/gone", "held": "acme/billing"}
    assert github.place(out, bindings, REPOSITORIES) == {"acme:billing": "s42"}
    assert out.left == {"GitHub repository without a usable service_id": ["acme:ledger: acme/ledger"], "GitHub repository of the same name only": ["FOO:pay: other/pay"],
                        "no GitHub repository": ["x", "y: bound to acme/gone, which is not among the repositories read"]}
    assert out.files[tmp_path / "teams/generated/github.json"]["projects"]["held"] == {"repository": "Acme/Billing"}


def test_every_repository_is_kept_and_a_later_run_drops_only_what_a_new_binding_makes_wrong(tmp_path: Path) -> None:
    path = tmp_path / "teams/generated/github.json"
    path.parent.mkdir(parents=True)
    path.write_text('{"projects": {"old": {"repository": "a/b"}, "acme:billing": {"candidates": ["a/b"]}, "moved": {"repository": "a/b"}}, "repositories": {"a/b": {"x": "1"}, "other/pay": {"service_id": "6", "y": "2"}}}')
    out = Output(tmp_path, "test")
    github.place(out, {"acme:billing": None, "old": None, "moved": "17 of gitlab"}, REPOSITORIES)
    assert out.files[path] == {"projects": {"acme:billing": {"repository": "Acme/Billing"}, "old": {"repository": "a/b"}},
                               "repositories": REPOSITORIES | {"a/b": {"x": "1"}}}
