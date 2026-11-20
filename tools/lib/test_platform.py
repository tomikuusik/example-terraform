import tempfile
from pathlib import Path

from tools.lib.platform import load_local

TF = r'''
# comment
locals {
  conventions = {
    permission_sets = { reader = ["codeviewer", "user"] }
    standard_groups = { "sonar-users" = "reader" }
    project_key_pattern = "^[a-z]+:\\S+$"
    note = "say \"hi\" $${not_a_template}"
    n    = 3
  }
}
'''


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tf = Path(tmp, "c.tf")
        tf.write_text(TF)
        c = load_local(tf, "conventions")
        assert c == {"permission_sets": {"reader": ["codeviewer", "user"]}, "standard_groups": {"sonar-users": "reader"},
                     "project_key_pattern": r"^[a-z]+:\S+$", "note": 'say "hi" ${not_a_template}', "n": 3}, c
        for bad in ('locals {\n  x = "${var.y}"\n}\n', 'locals {\n  x = var.y\n}\n', 'locals {\n  x = { a = "b-%{if true}c%{endif}" }\n}\n'):
            tf.write_text(bad)
            try:
                load_local(tf, "x")
            except ValueError:
                continue
            raise AssertionError(f"an expression must be refused: {bad!r}")
        tf.write_text("locals {\n  y = 1\n}\n")
        try:
            load_local(tf, "x")
            raise AssertionError("a missing local must be refused")
        except ValueError:
            pass


if __name__ == "__main__":
    main()
