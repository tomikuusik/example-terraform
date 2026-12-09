import dataclasses
import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from sonar_iac import cli
from sonar_iac.config import CONFIGURABLE, FILE, Config, ConfigError, build, load

REPO = Path(__file__).parents[1]
OTHER = {"stale_after_days": 1, "bootstrap_settings": "s.yaml"}


def toml(values: dict[str, object]) -> str:
    return "".join(f"{k} = {json.dumps(v)}\n" for k, v in values.items())


def test_the_committed_file_shows_every_key_at_its_default() -> None:
    values = tomllib.loads((REPO / FILE).read_text())
    assert set(values) == set(CONFIGURABLE), "sonar-iac.toml lists every configurable key"
    assert load(REPO, environ={}) == Config(root=REPO), "and each at its default"


def test_precedence_file_then_environment(tmp_path: Path) -> None:
    assert load(tmp_path, environ={}) == Config(root=tmp_path), "no file: the defaults"
    (tmp_path / FILE).write_text('stale_after_days = 30\nbootstrap_settings = "s.yaml"\n')
    cfg = load(tmp_path, environ={})
    assert (cfg.stale_after_days, cfg.bootstrap_settings_file) == (30, tmp_path / "s.yaml")
    assert load(environ={"SONAR_IAC_STALE_AFTER_DAYS": "7", "SONAR_IAC_ROOT": str(tmp_path)}).stale_after_days == 7
    other = tmp_path / "other.toml"
    other.write_text("stale_after_days = 5\n")
    assert load(tmp_path, environ={"SONAR_IAC_CONFIG": str(other)}).stale_after_days == 5
    assert load(tmp_path, other, environ={}).bootstrap_settings == Config().bootstrap_settings, "a named file replaces <root>/sonar-iac.toml"


def test_a_fixed_path_is_not_configurable(tmp_path: Path) -> None:
    for key in (f.name for f in dataclasses.fields(Config) if f.name not in (*CONFIGURABLE, "root")):
        (tmp_path / FILE).write_text(f'{key} = "x"\n')
        with pytest.raises(ConfigError, match=f"{key} is fixed"):
            load(tmp_path, environ={})


@pytest.mark.parametrize(("text", "environ", "names"), [
    ('data = "d"\n', {}, ["sonar-iac.toml", "unknown key data"]),
    ('data_dir = "d"\n', {}, ["sonar-iac.toml: data_dir is fixed"]),
    ('stale_after_days = "30"\n', {}, ["sonar-iac.toml: stale_after_days must be an integer"]),
    ('root = "/x"\n', {}, ["unknown key root"]),
    ("stale_after_days = \n", {}, ["sonar-iac.toml"]),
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


def test_a_broken_configuration_stops_the_command(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / FILE).write_text("nope = 1\n")
    with pytest.raises(SystemExit) as refused:
        cli.main(["--root", str(tmp_path), "folders"])
    assert "configuration:" in str(refused.value) and "unknown key nope" in str(refused.value)
