import pytest

from sonar_iac import cli
from sonar_iac.command import parser


def test_help_lists_every_command(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as done:
        cli.main(["--help"])
    out = capsys.readouterr().out
    assert done.value.code == 0 and all(f"\n    {c.name} " in out for c in cli.COMMANDS), out
    assert {c.name for c in cli.COMMANDS} >= {"folders", "issue-form", "issue", "rename", "cleanup", "candidates", "cleanup-issues", "approve-cleanup", "plan-csv"}


def test_a_command_is_required_and_has_its_own_help(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as refused:
        cli.main([])
    assert refused.value.code == 2
    with pytest.raises(SystemExit):
        cli.main(["rename", "--help"])
    assert "moved block" in capsys.readouterr().out, "the module's docstring"


def test_command_names_are_unique() -> None:
    names = [c.name for c in cli.COMMANDS]
    assert len(names) == len(set(names)) and parser("x", "", cli.COMMANDS)
