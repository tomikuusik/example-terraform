import tempfile
from pathlib import Path

from tools.lib.platform import FILES, PLATFORM_DIR, load_default

TF = r'''
# comment
variable "conventions" {
  type = object({ permission_sets = map(list(string)) })
  validation {
    condition     = alltrue([for s in values(var.conventions.permission_sets) : length(s) > 0])
    error_message = "x"
  }
  default = {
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
        c = load_default(tf, "conventions")
        assert c == {"permission_sets": {"reader": ["codeviewer", "user"]}, "standard_groups": {"sonar-users": "reader"},
                     "project_key_pattern": r"^[a-z]+:\S+$", "note": 'say "hi" ${not_a_template}', "n": 3}, c
        for bad in ('"${var.y}"', 'var.y', '{ a = "b-%{if true}c%{endif}" }'):
            tf.write_text(f'variable "x" {{\n  default = {bad}\n}}\n')
            try:
                load_default(tf, "x")
            except ValueError:
                continue
            raise AssertionError(f"an expression must be refused: {bad!r}")
        tf.write_text('variable "x" {\n  type = string\n}\n')
        try:
            load_default(tf, "x")
            raise AssertionError("a variable without default must be refused")
        except ValueError:
            pass
    for name, f in FILES.items():  # the committed files: a default for each
        load_default(Path(__file__).resolve().parents[2] / PLATFORM_DIR / f, name)


if __name__ == "__main__":
    main()
