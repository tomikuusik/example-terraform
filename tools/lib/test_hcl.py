import tempfile
from pathlib import Path
from typing import Any

import hcl2

from tools.lib.hcl import OPTIONS, Ref, block, ident, literal, modules, string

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
        tf.write_text('module "a_x" {\n  key  = "A:x"\n  tags = var.t\n}\n')
        Path(tmp, "outputs.tf").write_text('output "o" {\n  value = 1\n}\n')
        assert modules(Path(tmp)) == {"a_x": {"key": "A:x", "tags": "${var.t}"}}, modules(Path(tmp))

    assert string('Team "A"/B') == '"Team \\"A\\"/B"', "quotes escaped"
    assert string("x${y}%{z}é") == '"x$${y}%%{z}é"', "templates escaped, UTF-8 kept"
    assert ident("acme:pay-2") == "acme_pay_2" and ident("1st") == "_1st" and ident("") == "_"
    got = block("module", ["x"], [
        ("source", "../m"), ("key", 'a"${b}'), ("skip", None), ("group_roles", Ref('merge(local.team.group_roles, { "ops" = "admin" })')),
        ("binding", {"alm": "gh", "repository": "o/r"}), ("roles", {"Team X": "a", "true": "b"}), ("tags", ["a", "b"]), ("n", 1), ("ok", True),
        ("field_settings", {"s": [{"ruleKey": "java:S1"}]}),
    ])
    # the form tofu fmt leaves as it is
    assert got == '''module "x" {
  source      = "../m"
  key         = "a\\"$${b}"
  group_roles = merge(local.team.group_roles, { "ops" = "admin" })
  binding = {
    alm        = "gh"
    repository = "o/r"
  }
  roles = {
    "Team X" = "a"
    "true"   = "b"
  }
  tags = ["a", "b"]
  n    = 1
  ok   = true
  field_settings = {
    s = [
      {
        ruleKey = "java:S1"
      },
    ]
  }
}
''', got


if __name__ == "__main__":
    main()
