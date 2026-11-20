import tempfile
from pathlib import Path

from bootstrap.lib.hcl import dump_locals
from tools.lib.platform import load_local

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
# What `tofu fmt` leaves unchanged (checked once by hand: tofu fmt of this text is a no-op).
EXPECTED = r'''locals {
  instance = {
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
    text = dump_locals("instance", DATA)
    assert text == EXPECTED, text
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "i.tf").write_text(text)
        assert load_local(Path(tmp, "i.tf"), "instance") == DATA, "round trip through tools/lib/platform.py"


if __name__ == "__main__":
    main()
