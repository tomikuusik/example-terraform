import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from bootstrap.tests.fakes import FakeApi, instance
from sonar_iac_bootstrap import cli
from sonar_iac_bootstrap.sonar import Sonar

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The repository's data/ as it is before a bootstrap: no team folder, empty generated data; and an empty environment."""
    projects = REPO / "data" / "projects"

    def skipped(folder: str, names: list[str]) -> set[str]:
        teams = {n for n in names if (projects / n / "outputs.tf").is_file() and n != "_template"} if Path(folder) == projects else set()
        return teams | {n for n in names if n.startswith(".terraform") or ".tfstate" in n}

    shutil.copytree(REPO / "data", tmp_path / "data", ignore=skipped)
    (tmp_path / "data" / "projects" / "teams.tf").write_text("locals {\n  teams = {}\n}\n")
    for folder, names in (("platform", ("permission_templates", "quality_gates", "quality_profiles", "settings")), ("projects", ("applications", "portfolios"))):
        (tmp_path / "data" / folder / "generated").mkdir(exist_ok=True)
        for name in names:
            (tmp_path / "data" / folder / "generated" / f"{name}.json").write_text("{}\n")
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
    folder = repo / "data" / "projects" / "alpha" / "generated"
    assert sorted(f.name for f in folder.glob("*.json")) == ["a_b-2.json", "a_b.json", "acme_billing.json", "acme_ledger.json"]
    assert json.loads((folder / "acme_billing.json").read_text())["tags"] == ["java"]
    assert json.loads((repo / "data/platform/generated/quality_gates.json").read_text()).keys() == {"Strict"}
    assert adopt(repo) == {"applications": [], "portfolios": [], "projects": ["a:b", "a_b", "acme:billing", "acme:ledger"], "quality_gates": ["Strict"],
                           "permission_templates": {"Default template": "t1", "Acme": "t2"}, "quality_profiles": {"java/Team Java": "p-team"}}
    assert "alpha" in (repo / "data/projects/teams.tf").read_text()
    assert "Left as is" in capsys.readouterr().out


def test_one_project_keeps_the_rest_of_the_adopt_file(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use(monkeypatch, instance())
    path = repo / "environments/test/adopt.auto.tfvars.json"
    path.write_text('{"adopt": {"projects": ["old"], "applications": ["app"]}}')
    assert cli.main(["project", "acme:ledger", "--env", "test", "--team", "alpha"]) == 0
    assert adopt(repo) == {"projects": ["acme:ledger", "old"], "applications": ["app"]}
    assert [f.name for f in (repo / "data/projects/alpha/generated").glob("*.json")] == ["acme_ledger.json"]
    assert (repo / "data/platform/generated/quality_gates.json").read_text() == "{}\n"


def test_adopt_only_writes_the_adopt_file_and_no_data(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    api = instance()
    use(monkeypatch, api)
    before = {p: p.read_text() for p in (repo / "data").rglob("*") if p.is_file()}
    assert cli.main(["all", "--env", "test", "--adopt-only"]) == 0
    assert {p: p.read_text() for p in (repo / "data").rglob("*") if p.is_file()} == before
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
    assert not list((repo / "data/projects").glob("*/generated/*.json"))


def test_an_unreadable_project_writes_nothing(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    api = instance()
    api.routes["components/show"] = lambda **p: None
    use(monkeypatch, api)
    with pytest.raises(SystemExit, match="cannot read"):
        cli.main(["all", "--env", "test", "--team", "alpha"])
    assert not (repo / "environments/test/adopt.auto.tfvars.json").exists()
    assert not (repo / "data/projects/alpha").exists() and not list((repo / "data/projects").glob("*/generated/*.json"))


def test_a_missing_environment_stops(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use(monkeypatch, instance())
    with pytest.raises(SystemExit, match="environments/nope"):
        cli.main(["platform", "--env", "nope"])


def test_the_output_satisfies_the_terraform_schema(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use(monkeypatch, instance())
    assert cli.main(["all", "--env", "test", "--team", "alpha"]) == 0
    root = repo / "data" / "projects"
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
