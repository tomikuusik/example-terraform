import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
import requests

from sonar_iac_bootstrap import cli, github
from sonar_iac_bootstrap.sonar import Sonar
from tests.fakes import PROJECTS, FakeApi, instance

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The repository's platform/ and teams/ as they are before a bootstrap: no team folder, empty generated data; and an empty environment."""
    shutil.copytree(REPO / "platform", tmp_path / "platform", ignore=shutil.ignore_patterns(".terraform*"))
    for folder in ("_schema", "_template"):
        shutil.copytree(REPO / "teams" / folder, tmp_path / "teams" / folder, ignore=shutil.ignore_patterns(".terraform*"))
    for file in (REPO / "teams").glob("*.tf"):
        shutil.copy(file, tmp_path / "teams")
    (tmp_path / "teams" / "teams.tf").write_text("locals {\n  teams = {}\n}\n")
    for folder, names in (("platform", ("permission_templates", "quality_gates", "quality_profiles", "settings")), ("teams", ("applications", "portfolios"))):
        (tmp_path / folder / "generated").mkdir(exist_ok=True)
        for name in names:
            (tmp_path / folder / "generated" / f"{name}.json").write_text("{}\n")
    (tmp_path / "environments" / "test").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def use(monkeypatch: pytest.MonkeyPatch, api: FakeApi) -> None:
    monkeypatch.setattr(Sonar, "from_env", classmethod(lambda cls: api))


def adopt(repo: Path) -> dict[str, Any]:
    adopted: dict[str, Any] = json.loads((repo / "environments" / "test" / "adopt.auto.tfvars.json").read_text())["adopt"]
    return adopted


def test_all_writes_everything(repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    use(monkeypatch, instance())
    assert cli.main(["all", "--env", "test", "--team", "alpha"]) == 0
    folder = repo / "teams" / "alpha" / "data" / "generated"
    assert sorted(f.name for f in folder.glob("*.json")) == ["a_b-2.json", "a_b.json", "acme_billing.json", "acme_ledger.json"]
    assert json.loads((folder / "acme_billing.json").read_text())["tags"] == ["java"]
    assert json.loads((repo / "platform/generated/quality_gates.json").read_text()).keys() == {"Strict"}
    assert adopt(repo) == {"applications": [], "portfolios": [], "projects": ["a:b", "a_b", "acme:billing", "acme:ledger"], "quality_gates": ["Strict"],
                           "permission_templates": {"Default template": "t1", "Acme": "t2"}, "quality_profiles": {"java/Team Java": "p-team"}}
    assert "alpha" in (repo / "teams/teams.tf").read_text()
    assert "Left as is" in capsys.readouterr().out


def test_one_project_keeps_the_rest_of_the_adopt_file(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use(monkeypatch, instance())
    path = repo / "environments/test/adopt.auto.tfvars.json"
    path.write_text('{"adopt": {"projects": ["old"], "applications": ["app"]}}')
    assert cli.main(["projects", "acme:ledger", "--env", "test", "--team", "alpha"]) == 0
    assert adopt(repo) == {"projects": ["acme:ledger", "old"], "applications": ["app"]}
    assert [f.name for f in (repo / "teams/alpha/data/generated").glob("*.json")] == ["acme_ledger.json"]
    assert (repo / "platform/generated/quality_gates.json").read_text() == "{}\n"


def test_adopt_only_writes_the_adopt_file_and_no_data(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    api = instance()
    use(monkeypatch, api)
    before = {p: p.read_text() for folder in ("platform", "teams") for p in (repo / folder).rglob("*") if p.is_file()}
    assert cli.main(["all", "--env", "test", "--adopt-only"]) == 0
    assert {p: p.read_text() for folder in ("platform", "teams") for p in (repo / folder).rglob("*") if p.is_file()} == before
    assert adopt(repo)["projects"] == ["a:b", "a_b", "acme:billing", "acme:ledger"]
    assert adopt(repo)["quality_gates"] == ["Strict"]
    assert "components/show" not in api.requested and "rules/search" not in api.requested


def test_a_new_project_without_a_team_stops_before_any_project_is_read(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    api = instance()
    use(monkeypatch, api)
    with pytest.raises(SystemExit, match="--team"):
        cli.main(["all", "--env", "test"])
    assert "components/show" not in api.requested
    assert not (repo / "environments/test/adopt.auto.tfvars.json").exists()
    assert not list((repo / "teams").glob("*/data/generated/*.json"))


def test_an_unreadable_project_writes_nothing(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    api = instance()
    api.routes["components/show"] = lambda **p: None
    use(monkeypatch, api)
    with pytest.raises(SystemExit, match="cannot read"):
        cli.main(["all", "--env", "test", "--team", "alpha"])
    assert not (repo / "environments/test/adopt.auto.tfvars.json").exists()
    assert not (repo / "teams/alpha").exists() and not list((repo / "teams").glob("*/data/generated/*.json"))


def test_a_missing_environment_stops(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use(monkeypatch, instance())
    with pytest.raises(SystemExit, match="environments/nope"):
        cli.main(["platform", "--env", "nope"])


def test_the_output_satisfies_the_terraform_schema(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use(monkeypatch, instance(portfolios=True))
    assert cli.main(["all", "--env", "test", "--team", "alpha"]) == 0
    root = repo / "teams"
    tofu = ["tofu", f"-chdir={root}"]
    subprocess.run([*tofu, "init", "-input=false"], check=True, capture_output=True)
    subprocess.run([*tofu, "plan", "-input=false", "-out=plan"], check=True, capture_output=True)
    shown = subprocess.run([*tofu, "show", "-json", "plan"], check=True, capture_output=True, text=True).stdout
    planned = json.loads(shown)["output_changes"]["projects"]["after"]
    assert sorted(planned) == ["a:b", "a_b", "acme:billing", "acme:ledger"]
    assert planned["acme:billing"]["tags"] == ["java", "team-alpha"] and planned["acme:billing"]["gate"] == "Strict"


def test_the_connection_of_one_environment_never_fills_another(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    api = instance()
    use(monkeypatch, api)
    monkeypatch.setenv("MISE_ENV", "prod")
    with pytest.raises(SystemExit, match="MISE_ENV=prod"):
        cli.main(["all", "--env", "test", "--adopt-only"])
    assert api.requested == []


def test_github_sorts_the_projects_into_teams(repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    use(monkeypatch, instance())
    monkeypatch.setattr(github, "read_repositories", lambda orgs: {"acme/billing": {"service_id": "42", "languages": ["go", "java"]}, "acme/ledger": {"service_id": "7"}})
    held = repo / "teams/alpha/data/generated/own-name.json"
    held.parent.mkdir(parents=True)
    held.write_text('{"key": "acme:ledger", "name": "Old"}')
    shutil.copy(repo / "teams/_template/data/outputs.tf", held.parents[1])
    assert cli.main(["all", "--env", "test", "--team", "unowned", "--github-org", "acme"]) == 0
    assert (repo / "teams/s42/data/generated/acme_billing.json").is_file()
    assert json.loads(held.read_text())["name"] == "Ledger", "a project that a team folder holds stays there"
    assert not (repo / "teams/s7").exists()
    assert sorted(f.name for f in (repo / "teams/unowned/data/generated").glob("*.json")) == ["a_b-2.json", "a_b.json"]
    assert json.loads((repo / "teams/generated/github.json").read_text()) == {
        "projects": {"acme:billing": {"repository": "acme/billing"}, "acme:ledger": {"repository": "acme/ledger"}},
        "repositories": {"acme/billing": {"service_id": "42", "languages": ["go", "java"]}, "acme/ledger": {"service_id": "7"}}}
    assert "no GitHub repository: 2" in capsys.readouterr().out


def test_adopt_only_never_reads_github(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use(monkeypatch, instance())
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    assert cli.main(["all", "--env", "test", "--adopt-only", "--github-org", "acme"]) == 0


def test_a_held_project_keeps_a_tag_that_only_github_names(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The tag team-s7 belongs to no team folder, so without it in the data an apply would remove it."""
    use(monkeypatch, instance())
    monkeypatch.setitem(PROJECTS, "acme:ledger", PROJECTS["acme:ledger"] | {"tags": ["team-s7"]})
    monkeypatch.setattr(github, "read_repositories", lambda orgs: {"acme/ledger": {"service_id": "7"}})
    assert cli.main(["projects", "acme:ledger", "--env", "test", "--team", "alpha"]) == 0
    assert cli.main(["projects", "acme:ledger", "--env", "test", "--github-org", "acme"]) == 0
    assert json.loads((repo / "teams/alpha/data/generated/acme_ledger.json").read_text())["tags"] == ["team-s7"]


def test_nothing_is_read_or_written_when_github_fails(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    api = instance()
    use(monkeypatch, api)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    with pytest.raises(SystemExit, match="GITHUB_TOKEN"):
        cli.main(["all", "--env", "test", "--team", "unowned", "--github-org", "acme"])
    assert api.requested == [] and not (repo / "teams/unowned").exists() and not (repo / "teams/generated/github.json").exists()


def test_one_project_goes_to_the_team_that_github_names(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use(monkeypatch, instance())
    monkeypatch.setitem(PROJECTS, "acme:billing", PROJECTS["acme:billing"] | {"tags": ["java", "team-s42"]})
    monkeypatch.setattr(github, "read_repositories", lambda orgs: {"acme/billing": {"service_id": "42"}})
    assert cli.main(["projects", "acme:billing", "--env", "test", "--team", "unowned", "--github-org", "acme"]) == 0
    written = json.loads((repo / "teams/s42/data/generated/acme_billing.json").read_text())
    assert written["tags"] == ["java"], "teams/ adds the tag of the project's own folder"


@pytest.mark.parametrize(("command", "files"), [
    ("gates", {"platform/generated/quality_gates.json"}),
    ("settings", {"platform/generated/settings.json"}),
    ("platform", {f"platform/generated/{name}.json" for name in ("quality_gates", "quality_profiles", "permission_templates", "settings")}),
])
def test_a_command_writes_its_own_files_only(repo: Path, monkeypatch: pytest.MonkeyPatch, command: str, files: set[str]) -> None:
    use(monkeypatch, instance())
    assert cli.main([command, "--env", "test"]) == 0
    assert {str(p.relative_to(repo)) for folder in ("platform", "teams") for p in (repo / folder).glob("generated/*.json") if p.read_text() != "{}\n"} == files


def test_every_command_has_its_help(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    text = capsys.readouterr().out
    assert all(f"    {name} " in text for name in ("all", "platform", "gates", "profiles", "templates", "applications", "portfolios", "settings", "projects", "moves"))


def test_a_misspelled_project_is_named_before_a_team_is_asked_for(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use(monkeypatch, instance())
    for option in ([], ["--adopt-only"]):
        with pytest.raises(SystemExit, match="does not have, nothing written: acme:biling$"):
            cli.main(["projects", "acme:biling", "--env", "test", *option])


def test_settings_have_nothing_to_adopt(repo: Path) -> None:
    with pytest.raises(SystemExit):
        cli.main(["settings", "--env", "test", "--adopt-only"])


@pytest.mark.parametrize(("answer", "text"), [
    (requests.HTTPError("401 Client Error for url: http://fake/api/qualitygates/list"), "^nothing written: 401 Client Error for url: "),
    (requests.JSONDecodeError("Expecting value", "<html>", 0), "^nothing written: an answer is not JSON: check the URL in SONAR_HOST"),
])
def test_a_failed_request_is_one_line(repo: Path, monkeypatch: pytest.MonkeyPatch, answer: Exception, text: str) -> None:
    api = instance()
    api.routes["qualitygates/list"] = answer
    use(monkeypatch, api)
    with pytest.raises(SystemExit, match=text):
        cli.main(["gates", "--env", "test"])


def test_a_broken_data_file_is_named(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use(monkeypatch, instance())
    (repo / "platform/generated/quality_gates.json").write_text("{,}")
    with pytest.raises(SystemExit, match="^nothing written: .*platform/generated/quality_gates.json: "):
        cli.main(["gates", "Strict", "--env", "test"])


def test_a_project_says_what_differs_from_the_defaults_of_its_team(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without the null, the default of the team would change the gate and the visibility of a project that has the usual ones."""
    use(monkeypatch, instance())
    data = repo / "teams/alpha/data"
    shutil.copytree(repo / "teams/_template/data", data)
    (data / "defaults.json").write_text('{"gate": "Strict", "visibility": "public", "webhooks": {"CI": "https://ci.example.com"}}')
    assert cli.main(["projects", "acme:ledger", "acme:billing", "--env", "test", "--team", "alpha"]) == 0
    ledger, billing = (json.loads((data / f"generated/acme_{name}.json").read_text()) for name in ("ledger", "billing"))
    assert ledger == {"key": "acme:ledger", "name": "Ledger", "gate": None, "visibility": None}
    assert (billing["gate"], billing["visibility"]) == ("Strict", "public")


def test_a_new_run_keeps_what_was_written_by_hand(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The bootstrap does not read webhooks: without this, the next apply would delete them."""
    use(monkeypatch, instance())
    file = repo / "teams/alpha/data/generated/acme_ledger.json"
    assert cli.main(["projects", "acme:ledger", "--env", "test", "--team", "alpha"]) == 0
    by_hand = {"access": {"ci": ["g"]}, "webhooks": {"CI": "https://ci.example.com"}, "links": {"Docs": "https://docs.example.com"}, "permissions": {"g": ["user"]}, "new_code_days": 30}
    file.write_text(json.dumps(json.loads(file.read_text()) | by_hand | {"name": "Old name"}))
    assert cli.main(["projects", "acme:ledger", "--env", "test"]) == 0
    assert json.loads(file.read_text()) == {"key": "acme:ledger", "name": "Ledger"} | by_hand
