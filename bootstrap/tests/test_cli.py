import argparse
from pathlib import Path

import pytest
from sonar_iac_bootstrap import cli

from sonar_iac.command import Command
from sonar_iac.config import Config


def test_help_lists_every_step_and_part(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as done:
        cli.main(["--help"])
    out = capsys.readouterr().out
    assert done.value.code == 0 and all(f"\n    {c.name}" in out for c in [*cli.STEPS, *cli.PARTS]), out
    assert [c.name for c in cli.STEPS] == ["all", "fetch", "transform", "generate"] and "moved" in {c.name for c in cli.PARTS}


@pytest.fixture
def ran(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[tuple[str, tuple[str, ...]]]:
    """A repository with the environments main and test; the parts the steps run are recorded, not run."""
    calls: list[tuple[str, tuple[str, ...]]] = []
    monkeypatch.setattr(cli, "part", lambda cfg, command, *argv: calls.append((command.name, argv)))
    for name in ("SETTINGS", "ONBOARD", "FORCE", "NO_GITHUB", "INTO"):
        monkeypatch.delenv(name, raising=False)
    for env in ("main", "test"):
        (tmp_path / "environments" / env).mkdir(parents=True)
    monkeypatch.setenv("SONAR_IAC_ROOT", str(tmp_path))
    return calls


def test_steps_run_their_parts_with_the_settings(ran: list[tuple[str, tuple[str, ...]]], monkeypatch: pytest.MonkeyPatch,
                                                 capsys: pytest.CaptureFixture[str]) -> None:
    cli.main(["all"])
    assert [name for name, _ in ran] == ["fetch-sonarqube", "fetch-github", "transform-properties", "transform-match",
                                         "generate-config", "issue-form", "generate-imports", "generate-unmanaged", "generate-cleanup"], ran
    assert all(argv == (("--env", "main") if name in ("fetch-sonarqube", "generate-imports", "generate-unmanaged") else ()) for name, argv in ran), \
        "no flag, no variable: every part takes the configuration's settings"
    out = capsys.readouterr().out
    assert "tofu plan -out=plan.tfplan" in out and "environments/main\n" in out and "mise run plan:csv -- main" in out, "all prints the manual steps"

    ran.clear()
    monkeypatch.setenv("SETTINGS", "x.yaml")
    monkeypatch.setenv("ONBOARD", "none")
    monkeypatch.setenv("FORCE", "1")
    monkeypatch.setenv("NO_GITHUB", "1")
    cli.main(["fetch"])
    cli.main(["transform"])
    cli.main(["generate"])
    assert ran[0] == ("fetch-sonarqube", ("--env", "main")) and ran[1] == ("generate-config", ("--settings", "x.yaml", "--force", "--onboard", "none")), ran
    assert "skipping the GitHub match" in capsys.readouterr().out

    ran.clear()
    cli.main(["generate", "--settings", "y.yaml", "--onboard", "s1 a:b"])
    assert ran[0][1] == ("--settings", "y.yaml", "--force", "--onboard", "s1 a:b"), "a flag wins over the environment"


def test_another_environment_is_only_adopted(ran: list[tuple[str, tuple[str, ...]]], capsys: pytest.CaptureFixture[str]) -> None:
    cli.main(["all", "test"])
    assert ran == [("fetch-sonarqube", ("--env", "test")), ("generate-imports", ("--env", "test")), ("generate-unmanaged", ("--env", "test"))], \
        "no GitHub, no data files, no cleanup CSVs"
    out = capsys.readouterr().out
    assert "nothing to transform for test" in out and "mise run plan:csv -- test" in out
    with pytest.raises(SystemExit, match="not an environment: environments/nope - one of: main test"):
        cli.main(["generate", "nope"])


def test_part_parses_the_parts_own_flags(capsys: pytest.CaptureFixture[str]) -> None:
    got: list[argparse.Namespace] = []
    command = Command("x", "", lambda p: p.add_argument("--settings", default="d"), lambda args, cfg: got.append(args))
    cli.part(Config(), command, "--settings", "s.yaml")
    cli.part(Config(), command)
    assert [g.settings for g in got] == ["s.yaml", "d"] and capsys.readouterr().err == "==> x\n==> x\n"


def test_into_onboards_another_environment(ran: list[tuple[str, tuple[str, ...]]], monkeypatch: pytest.MonkeyPatch) -> None:
    """SQ-159: INTO names the environment of every step; generate writes its own folders, imports.tf and catch-all map."""
    monkeypatch.setenv("INTO", "test")
    monkeypatch.setenv("ONBOARD", "s42")
    cli.main(["all"])
    assert ran == [("fetch-sonarqube", ("--env", "test")), ("generate-config", ("--onboard", "s42", "--into", "test")),
                   ("generate-imports", ("--env", "test")), ("generate-unmanaged", ("--env", "test"))], ran
    with pytest.raises(SystemExit, match="--into test and the environment main differ"):
        cli.main(["generate", "main"])
