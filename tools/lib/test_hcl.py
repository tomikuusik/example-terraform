import tempfile
from pathlib import Path
from typing import Any

import hcl2

from tools.lib.hcl import OPTIONS, literal

TF = r'''
# comment
module "m" {
  value = {
    permission_sets = { reader = ["codeviewer", "user"] }
    standard_groups = { "sonar-users" = "reader" }
    project_key_pattern = "^[a-z]+:\\S+$"
    note = "say \"hi\" $${not_a_template}"
    n    = 3
  }
}
'''


def value(tf: Path) -> Any:
    with tf.open() as f:
        return literal(hcl2.load(f, serialization_options=OPTIONS)["module"][0]["m"]["value"], "m")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tf = Path(tmp, "c.tf")
        tf.write_text(TF)
        c = value(tf)
        assert c == {"permission_sets": {"reader": ["codeviewer", "user"]}, "standard_groups": {"sonar-users": "reader"},
                     "project_key_pattern": r"^[a-z]+:\S+$", "note": 'say "hi" ${not_a_template}', "n": 3}, c
        for bad in ('"${var.y}"', 'var.y', '{ a = "b-%{if true}c%{endif}" }'):
            tf.write_text(f'module "m" {{\n  value = {bad}\n}}\n')
            try:
                value(tf)
            except ValueError:
                continue
            raise AssertionError(f"an expression must be refused: {bad!r}")


if __name__ == "__main__":
    main()
