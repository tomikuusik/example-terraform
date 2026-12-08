import dataclasses
import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from sonar_iac import cli
from sonar_iac.config import FILE, Config, ConfigError, build, load
from sonar_iac.hcl import modules
from tests.helpers import write

REPO = Path(__file__).parents[1]
# every key of the file, none at its default
OTHER = {"data_dir": "d", "modules_dir": "m", "environments_dir": "e", "main_environment": "prod", "sample_environments": ["demo"],
         "reports_dir": "r", "issue_form": "form.yml", "stale_after_days": 1, "issue_env_var": "REQ", "issue_body_env_var": "BODY",
         "bootstrap_dir": "b", "bootstrap_settings": "s.yaml"}


def toml(values: dict[str, object]) -> str:
    return "".join(f"{k} = {json.dumps(v)}\n" for k, v in values.items())


def test_the_committed_file_shows_every_key_at_its_default() -> None:
    values = tomllib.loads((REPO / FILE).read_text())
    assert set(values) == {f.name for f in dataclasses.fields(Config)} - {"root"}, "sonar-iac.toml lists every key"
    assert load(REPO, environ={}) == Config(root=REPO), "and each at its default"


def test_precedence_file_then_environment(tmp_path: Path) -> None:
    assert load(tmp_path, environ={}) == Config(root=tmp_path), "no file: the defaults"
    (tmp_path / FILE).write_text('data_dir = "d"\nstale_after_days = 30\n')
    cfg = load(tmp_path, environ={})
    assert (cfg.data, cfg.stale_after_days, cfg.reports) == (tmp_path / "d", 30, tmp_path / ".reports")
    env = {"SONAR_IAC_STALE_AFTER_DAYS": "7", "SONAR_IAC_SAMPLE_ENVIRONMENTS": "a, b", "SONAR_IAC_REPORTS_DIR": "out", "SONAR_IAC_ROOT": str(tmp_path)}
    cfg = load(environ=env)
    assert (cfg.stale_after_days, cfg.sample_environments, cfg.reports, cfg.data) == (7, ["a", "b"], tmp_path / "out", tmp_path / "d")
    other = tmp_path / "other.toml"
    other.write_text('main_environment = "prod"\n')
    assert load(tmp_path, environ={"SONAR_IAC_CONFIG": str(other)}).main == tmp_path / "environments/prod"
    assert load(tmp_path, other, environ={}).data == tmp_path / "data", "a named file replaces <root>/sonar-iac.toml"


@pytest.mark.parametrize(("text", "environ", "names"), [
    ('data = "d"\n', {}, ["sonar-iac.toml", "unknown key data"]),
    ('stale_after_days = "30"\n', {}, ["sonar-iac.toml: stale_after_days must be an integer"]),
    ("sample_environments = \"example\"\n", {}, ["sonar-iac.toml: sample_environments must be a list"]),
    ('root = "/x"\n', {}, ["unknown key root"]),
    ("data_dir = \n", {}, ["sonar-iac.toml"]),
    ("", {"SONAR_IAC_STALE_AFTER_DAYS": "soon"}, ["SONAR_IAC_STALE_AFTER_DAYS must be an integer"]),
    ("", {"SONAR_IAC_CONFIG": "nope.toml"}, ["nope.toml"]),
])
def test_an_error_names_the_key_and_the_file(tmp_path: Path, text: str, environ: dict[str, str], names: list[str]) -> None:
    (tmp_path / FILE).write_text(text)
    with pytest.raises(ConfigError) as refused:
        load(tmp_path, environ=environ)
    assert all(n in str(refused.value) for n in names), refused.value


def test_build_any_dataclass() -> None:
    @dataclass(frozen=True)
    class Inner:
        on: bool = True
        names: dict[str, list[str]] = field(default_factory=dict)

    @dataclass(frozen=True)
    class Outer:
        inner: Inner = field(default_factory=Inner)
        path: Path = Path("p")
        maybe: str | None = None

    got = build(Outer, {"inner": {"on": False, "names": {"a": ["x"]}}, "path": "q", "maybe": "m", "extra": 1}, "f.yaml", ignore=("extra",))
    assert got == Outer(Inner(False, {"a": ["x"]}), Path("q"), "m")
    assert build(Outer, {"inner": None, "maybe": None}, "f.yaml") == Outer(), "a key without a value keeps its default"
    for values, message in (({"inner": {"on": 1}}, "f.yaml: inner: on must be true or false, got 1"), ({"inner": []}, "f.yaml: inner must be a table"),
                            ({"inner": {"names": {"a": "x"}}}, "f.yaml: inner: names.a must be a list"), ({"nope": 1}, "f.yaml: unknown key nope")):
        with pytest.raises(ConfigError) as refused:
            build(Outer, values, "f.yaml")
        assert message in str(refused.value), refused.value


def test_commands_follow_a_configuration_with_every_key_changed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / FILE).write_text(toml(OTHER))
    assert all(getattr(load(tmp_path, environ={}), k) != getattr(Config(), k) for k in OTHER), "every key is overridden"
    write(tmp_path / "d/quality_gates/strict.tf", 'module "strict" {\n  name = "Strict"\n}\n')
    write(tmp_path / "d/quality_profiles/java_p.tf", 'module "java_p" {\n  name     = "P"\n  language = "java"\n}\n')
    write(tmp_path / "d/projects/team_x/_team.tf", "locals {\n  team = {}\n}\n")
    write(tmp_path / "e/base.tfvars.json", json.dumps({"permission_sets": {"dev": ["user"]}}))
    for env in ("prod", "test", "demo"):
        write(tmp_path / f"e/{env}/main.tf", "")
    write(tmp_path / "e/test/plan.json", '{"resource_changes": []}')
    for kind in ("applications", "portfolios"):
        (tmp_path / "d" / kind).mkdir()
    run = lambda *argv: cli.main(["--root", str(tmp_path), *argv])  # noqa: E731

    monkeypatch.setenv("REQ", json.dumps({"action": "create", "team": "team_x", "key": "a:b", "name": "B", "quality_gate": "strict", "group_roles": "G: dev"}))
    run("issue")
    project = modules(tmp_path / "d/projects/team_x")["a_b"]
    assert project["source"] == "../../../m/project" and project["quality_gate"] == "${var.gates.strict.name}", project
    teams = (tmp_path / "e/prod/teams.tf").read_text()
    assert 'source      = "../../d/projects/team_x"' in teams and not (tmp_path / "e/main").exists(), "teams.tf in the main environment"
    with pytest.raises(SystemExit) as fresh:
        run("folders", "--check")
    assert fresh.value.code == 0, "the generated files followed the issue"
    run("issue-form")
    assert "- team_x" in (tmp_path / "form.yml").read_text() and "Sets: dev" in (tmp_path / "form.yml").read_text()
    run("candidates")
    assert [c["id"] for c in json.loads((tmp_path / "r/candidates.json").read_text())["candidates"]] == ["profile:java_p"]
    run("plan-csv", "test")
    assert (tmp_path / "r/test/plan.csv").exists()
    run("rename", "a:b", "a:c")
    assert (tmp_path / "d/projects/team_x/a_c.tf").exists()
    monkeypatch.setenv("BODY", "<!-- cleanup:project:a:c -->")
    run("approve-cleanup")
    assert not (tmp_path / "d/projects/team_x/a_c.tf").exists()


def test_a_broken_configuration_stops_the_command(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / FILE).write_text("nope = 1\n")
    with pytest.raises(SystemExit) as refused:
        cli.main(["--root", str(tmp_path), "folders"])
    assert "configuration:" in str(refused.value) and "unknown key nope" in str(refused.value)
