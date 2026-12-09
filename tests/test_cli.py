from pathlib import Path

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


@pytest.fixture
def decisions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    return tmp_path


def refused(capsys: pytest.CaptureFixture[str], *argv: str) -> str:
    with pytest.raises(SystemExit) as done:
        cli.main(list(argv))
    message = done.value.code
    assert isinstance(message, str) and "Traceback" not in message and "\n" not in message, message
    return message


def test_plan_csv_without_a_plan_gives_one_line(decisions: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert "plan.json" in refused(capsys, "plan-csv", "nope")
    assert "x.json" in refused(capsys, "plan-csv", "--plan", "x.json")


def test_plan_csv_paths_are_not_templates(decisions: Path) -> None:
    (decisions / "p.json").write_text('{"resource_changes": []}')
    cli.main(["plan-csv", "--plan", "p.json", "--out", "{env}/{x}.csv"])
    assert (decisions / "{env}/{x}.csv").exists()


def test_plan_csv_with_invalid_json(decisions: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (decisions / "p.json").write_text("{")
    assert "invalid input" in refused(capsys, "plan-csv", "--plan", "p.json")


def test_cleanup_with_a_missing_or_empty_csv(decisions: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert "nope.csv" in refused(capsys, "cleanup", "nope.csv")
    (decisions / "empty.csv").write_text("")
    refused(capsys, "cleanup", "empty.csv")


def test_issue_with_a_missing_form_file(decisions: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ISSUE_BODY", "x")
    assert "sonarqube-project.yml" in refused(capsys, "issue")


def test_candidates_with_a_missing_usage_file(decisions: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert "u.json" in refused(capsys, "candidates", "--usage", "u.json")
