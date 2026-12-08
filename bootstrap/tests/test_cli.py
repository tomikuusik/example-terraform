import argparse
from pathlib import Path

import pytest
from sonar_iac_bootstrap import cli

from sonar_iac.command import Command


def test_help_lists_every_step_and_part(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as done:
        cli.main(["--help"])
    out = capsys.readouterr().out
    assert done.value.code == 0 and all(f"\n    {c.name}" in out for c in [*cli.STEPS, *cli.PARTS]), out
    assert [c.name for c in cli.STEPS] == ["all", "fetch", "transform", "generate"] and "moved" in {c.name for c in cli.PARTS}


def test_steps_run_their_parts_with_the_settings(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    ran: list[tuple[str, tuple[str, ...]]] = []
    monkeypatch.setattr(cli, "part", lambda command, *argv: ran.append((command.name, argv)))
    for name in ("SETTINGS", "ONBOARD", "FORCE", "NO_GITHUB"):
        monkeypatch.delenv(name, raising=False)

    cli.main(["all"])
    s = ("--settings", "bootstrap/bootstrap.yaml")
    assert ran == [("fetch-sonarqube", ()), ("fetch-github", s), ("transform-properties", s), ("transform-match", s),
                   ("generate-config", s), ("issue-form", ()), ("generate-imports", ()), ("generate-cleanup", s)], ran
    assert "tofu plan -out=plan.tfplan" in capsys.readouterr().out, "all prints the manual steps"

    ran.clear()
    monkeypatch.setenv("SETTINGS", "x.yaml")
    monkeypatch.setenv("ONBOARD", "none")
    monkeypatch.setenv("FORCE", "1")
    monkeypatch.setenv("NO_GITHUB", "1")
    cli.main(["fetch"])
    cli.main(["transform"])
    cli.main(["generate"])
    assert ran[0] == ("fetch-sonarqube", ()) and ran[1] == ("generate-config", ("--settings", "x.yaml", "--force", "--onboard", "none")), ran
    assert "skipping the GitHub match" in capsys.readouterr().out

    ran.clear()
    cli.main(["generate", "--settings", "y.yaml", "--onboard", "s1 a:b"])
    assert ran[0][1] == ("--settings", "y.yaml", "--force", "--onboard", "s1 a:b"), "a flag wins over the environment"


def test_part_parses_the_parts_own_flags(capsys: pytest.CaptureFixture[str]) -> None:
    got: list[argparse.Namespace] = []
    command = Command("x", "", lambda p: p.add_argument("--settings", default="d"), got.append)
    cli.part(command, "--settings", "s.yaml")
    cli.part(command)
    assert [g.settings for g in got] == ["s.yaml", "d"] and capsys.readouterr().err == "==> x\n==> x\n"
