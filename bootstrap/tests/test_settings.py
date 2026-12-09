from pathlib import Path

import pytest
from sonar_iac_bootstrap.settings import Settings, load_settings, settings_for
from sonar_iac_bootstrap.workspace import Workspace

from sonar_iac.config import FILE, Config, ConfigError, load

BOOTSTRAP = Path(__file__).parents[1]


def test_the_committed_settings_are_the_defaults() -> None:
    assert load_settings(BOOTSTRAP / "bootstrap.yaml") == Settings(), "bootstrap.yaml shows every key with its default"
    assert load_settings(None) == Settings()


def test_a_file_sets_only_its_keys(tmp_path: Path) -> None:
    f = tmp_path / "s.yaml"
    f.write_text("github:\n  orgs: [acme]\n  match:\n    ignore_case: false\nmanage_alm: true\nmatched_binding_alm:\nstandard_tags: [x]\n")
    s = load_settings(f)
    assert (s.github.orgs, s.github.match.ignore_case, s.manage_alm, s.matched_binding_alm, s.standard_tags) == (["acme"], False, True, None, ["x"])
    assert s.github.host == "github.com" and s.github.match.key_patterns == Settings().github.match.key_patterns and s.cleanup_after_days == 180


@pytest.mark.parametrize(("text", "message"), [
    ("cleanup_after_day: 90\n", "s.yaml: unknown key cleanup_after_day"),
    ("cleanup_after_days: soon\n", "s.yaml: cleanup_after_days must be an integer, got 'soon'"),
    ("github:\n  orgs: acme\n", "s.yaml: github: orgs must be a list"),
    ("manage_profile_rules: maybe\n", "s.yaml: manage_profile_rules must be true or false"),
    ("github:\n  match:\n    ignore_case: 1\n", "s.yaml: github: match: ignore_case must be true or false"),
])
def test_an_error_names_the_key_and_the_file(tmp_path: Path, text: str, message: str) -> None:
    (tmp_path / "s.yaml").write_text(text)
    with pytest.raises(ConfigError) as refused:
        load_settings(tmp_path / "s.yaml")
    assert message in str(refused.value), refused.value


def test_settings_for_a_part(tmp_path: Path) -> None:
    cfg = Config(root=tmp_path)
    assert settings_for(None, cfg) == Settings(), "no file at bootstrap_settings: the defaults"
    (tmp_path / "bootstrap").mkdir()
    (tmp_path / "bootstrap/bootstrap.yaml").write_text("cleanup_after_days: 30\n")
    assert settings_for(None, cfg).cleanup_after_days == 30
    (tmp_path / "other.yaml").write_text("cleanup_after_days: 60\n")
    assert settings_for(str(tmp_path / "other.yaml"), cfg).cleanup_after_days == 60, "--settings wins"
    with pytest.raises(ConfigError, match="no such settings file"):
        settings_for(str(tmp_path / "nope.yaml"), cfg)


def test_a_workspace_per_environment_under_the_bootstrap_dir(tmp_path: Path) -> None:
    cfg = Config(root=tmp_path, bootstrap_dir=Path("b"))
    ws = Workspace.of(cfg)
    assert (ws.snapshot, ws.model, ws.reports) == (tmp_path / "b/prod/raw/sonarqube", tmp_path / "b/prod/derived/model.json", tmp_path / "b/prod/reports")
    assert Workspace.of(cfg, "test").snapshot == tmp_path / "b/test/raw/sonarqube", "another environment, another instance"


def test_the_configuration_file_names_the_settings_file(tmp_path: Path) -> None:
    (tmp_path / FILE).write_text('bootstrap_settings = "mine.yaml"\n')
    (tmp_path / "mine.yaml").write_text("cleanup_after_days: 45\n")
    assert settings_for(None, load(tmp_path, environ={})).cleanup_after_days == 45
