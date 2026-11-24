import tempfile
from pathlib import Path

from bootstrap.lib.hcl import dump_default
from tools.lib.platform import load_default

DATA = {
    "settings": {"sonar.a": "1", "sonar.dbcleaner.daysBeforeDeletingClosedIssues": "30"},
    "multi_settings": {"sonar.global.exclusions": ["**/gen/**", "x${y}"]},
    "field_settings": {"sonar.issue.ignore.multicriteria": [{"ruleKey": "java:S1", "resourceKey": "**/legacy/**"}]},
    "secured_settings": [],
    "new_code_period": {"type": "NUMBER_OF_DAYS", "value": "14"},
    "n": 3,
    "b": True,
    "groups": {"sonar-users": "reader", "Team A/B": 'say "hi" \\S'},
}
OTHER = 'variable "other" {\n  default = { x = 1 }\n}\n'
TEMPLATE = '# header\nvariable "instance" {\n  type = any\n\n  default = {}\n}\n\n' + OTHER
# What `tofu fmt` leaves unchanged (checked once by hand: tofu fmt of this text is a no-op).
EXPECTED = r'''# header
variable "instance" {
  type = any

  default = {
    settings = {
      "sonar.a"                                        = "1"
      "sonar.dbcleaner.daysBeforeDeletingClosedIssues" = "30"
    }
    multi_settings = {
      "sonar.global.exclusions" = ["**/gen/**", "x$${y}"]
    }
    field_settings = {
      "sonar.issue.ignore.multicriteria" = [
        { ruleKey = "java:S1", resourceKey = "**/legacy/**" },
      ]
    }
    secured_settings = []
    new_code_period = {
      type  = "NUMBER_OF_DAYS"
      value = "14"
    }
    n = 3
    b = true
    groups = {
      sonar-users = "reader"
      "Team A/B"  = "say \"hi\" \\S"
    }
  }
}

''' + OTHER


def main() -> None:
    text = dump_default(TEMPLATE, "instance", DATA)
    assert text == EXPECTED, text
    assert dump_default(text, "instance", DATA) == EXPECTED, "rewriting a written file replaces its default"
    other = EXPECTED.replace(OTHER, 'variable "other" {\n  default = {\n    x = 2\n  }\n}\n')
    assert dump_default(text, "other", {"x": 2}) == other, "only the named variable's default"
    try:
        dump_default(text, "missing", {})
        raise AssertionError("an unknown variable must be refused")
    except ValueError:
        pass
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "i.tf").write_text(text)
        assert load_default(Path(tmp, "i.tf"), "instance") == DATA, "round trip through tools/lib/platform.py"


if __name__ == "__main__":
    main()
