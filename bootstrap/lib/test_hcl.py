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
TEMPLATE = 'variable "instance" {\n  type = any\n\n  default = {}\n}\n'
# What `tofu fmt` leaves unchanged (checked once by hand: tofu fmt of this text is a no-op).
EXPECTED = r'''variable "instance" {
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
'''


def main() -> None:
    text = dump_default(TEMPLATE, DATA)
    assert text == EXPECTED, text
    assert dump_default(text, DATA) == EXPECTED, "rewriting a written file replaces its default"
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "i.tf").write_text(text)
        assert load_default(Path(tmp, "i.tf"), "instance") == DATA, "round trip through tools/lib/platform.py"


if __name__ == "__main__":
    main()
