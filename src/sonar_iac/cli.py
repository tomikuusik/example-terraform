"""sonar-iac: the day-to-day tools for the data files OpenTofu applies. Each command reads and writes local files
only: none calls SonarQube or runs OpenTofu (bin/tofu-* do). Run one from the repository root:

  uv run sonar-iac <command> --help
"""

from collections.abc import Sequence

from sonar_iac import approve_cleanup, candidates, cleanup, cleanup_issues, folders, issue_form, issue_to_project, plan_csv, rename_project
from sonar_iac.command import Command, dispatch

# A new command: a module with a COMMAND, listed here.
COMMANDS: list[Command] = [
    folders.COMMAND,
    issue_form.COMMAND,
    issue_to_project.COMMAND,
    rename_project.COMMAND,
    cleanup.COMMAND,
    candidates.COMMAND,
    cleanup_issues.COMMAND,
    approve_cleanup.COMMAND,
    plan_csv.COMMAND,
]


def main(argv: Sequence[str] | None = None) -> None:
    dispatch("sonar-iac", __doc__ or "", COMMANDS, argv)
