from pathlib import Path
from typing import Any

import hcl2
import pytest

from sonar_iac.hcl import OPTIONS, Ref, block, ident, key, literal, locals_value, modules, string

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


def test_literal(tmp_path: Path) -> None:
    tf = tmp_path / "c.tf"
    tf.write_text(TF)
    c = value(tf)
    assert c == {"permission_sets": {"reader": ["codeviewer", "user"]}, "standard_groups": {"sonar-users": "reader"},
                 "project_key_pattern": r"^[a-z]+:\S+$", "note": 'say "hi" ${not_a_template}', "n": 3}, c


@pytest.mark.parametrize("bad", ['"${var.y}"', "var.y", '{ a = "b-%{if true}c%{endif}" }'])
def test_an_expression_is_refused(tmp_path: Path, bad: str) -> None:
    tf = tmp_path / "c.tf"
    tf.write_text(f'module "m" {{\n  value = {bad}\n}}\n')
    with pytest.raises(ValueError):
        value(tf)


def test_modules(tmp_path: Path) -> None:
    (tmp_path / "c.tf").write_text('module "a_x" {\n  key  = "A:x"\n  tags = var.t\n}\n')
    (tmp_path / "outputs.tf").write_text('output "o" {\n  value = 1\n}\n')
    assert modules(tmp_path) == {"a_x": {"key": "A:x", "tags": "${var.t}"}}, modules(tmp_path)


def test_string_and_ident() -> None:
    assert string('Team "A"/B') == '"Team \\"A\\"/B"', "quotes escaped"
    assert string("x${y}%{z}é") == '"x$${y}%%{z}é"', "templates escaped, UTF-8 kept"
    assert ident("acme:pay-2") == "acme_pay_2" and ident("1st") == "_1st" and ident("") == "_"


def test_block_is_in_tofu_fmt_form() -> None:
    got = block("module", ["x"], [
        ("source", "../m"), ("key", 'a"${b}'), ("skip", None), ("group_roles", Ref('merge(local.team.group_roles, { "ops" = "admin" })')),
        ("binding", {"alm": "gh", "repository": "o/r"}), ("roles", {"Team X": "a", "true": "b"}), ("tags", ["a", "b"]), ("n", 1), ("ok", True),
        ("field_settings", {"s": [{"ruleKey": "java:S1"}]}),
    ])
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


def test_key_with_trailing_newline_is_quoted() -> None:
    assert key("a") == "a"
    assert key("a\n") == '"a\\n"'


def test_locals_value(tmp_path: Path) -> None:
    tf = tmp_path / "r.tf"
    assert locals_value(tf, "r") is None, "no file"
    tf.write_text('locals {\n  other = 1\n  r = { group_permissions = { Devs = ["user"] }, quality_gate = "Strict" }\n}\n')
    assert locals_value(tf, "r") == {"group_permissions": {"Devs": ["user"]}, "quality_gate": "Strict"}
    assert locals_value(tf, "missing") is None
    tf.write_text("locals {\n  r = {}\n}\n")
    assert locals_value(tf, "r") == {}
