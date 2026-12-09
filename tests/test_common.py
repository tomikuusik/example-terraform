from pathlib import Path

from sonar_iac.common import keep_history, load_yaml


def test_keep_history(tmp_path: Path) -> None:
    report = tmp_path / "r.md"
    report.write_text("x")
    assert keep_history(report).read_text() == "x" and keep_history(report).parent.parent.name == "history"


def test_load_yaml(tmp_path: Path) -> None:
    (tmp_path / "d.yaml").write_text("b: 1\na: ü\n")
    assert load_yaml(tmp_path / "d.yaml") == {"b": 1, "a": "ü"}


def test_keep_history_puts_one_run_in_one_folder(tmp_path: Path) -> None:
    a, b = tmp_path / "a.md", tmp_path / "b.csv"
    a.write_text("a")
    b.write_text("b")
    first = keep_history(a, b)
    assert (first.parent / "b.csv").read_text() == "b"
