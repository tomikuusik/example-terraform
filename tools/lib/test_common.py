import tempfile
from pathlib import Path

from tools.lib.common import dump_yaml, keep_history, load_yaml


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp, "r.md")
        report.write_text("x")
        assert keep_history(report).read_text() == "x" and keep_history(report).parent.parent.name == "history"
        Path(tmp, "d.yaml").write_text(dump_yaml({"b": 1, "a": "ü"}, "s.json", "# h\n"))
        assert Path(tmp, "d.yaml").read_text() == "# h\n# yaml-language-server: $schema=s.json\nb: 1\na: ü\n"
        assert load_yaml(Path(tmp, "d.yaml")) == {"b": 1, "a": "ü"}


if __name__ == "__main__":
    main()
