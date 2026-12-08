from bootstrap.lib.hcl import Ref, block, ident, string


def main() -> None:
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
