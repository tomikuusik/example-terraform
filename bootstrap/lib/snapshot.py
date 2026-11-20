"""Reading quirks of the raw SonarQube snapshot, shared by the generate steps."""

from tools.lib.common import Json


def main_branch(p: Json) -> str:
    return next((b["name"] for b in p.get("branches", []) if b.get("isMain")), "main")


def project_period(p: Json) -> Json | None:
    """The project's own new code period, or None if it inherits the instance one.

    SonarQube (checked on 26.11) stores a period set for the project on its main branch:
    new_code_periods/show?project= then answers inherited with the instance value, and only
    new_code_periods/list has it - as the main branch entry."""
    show = p.get("new_code_period") or {}
    if show and not show.get("inherited"):
        return show
    return next((x for x in p.get("branch_new_code_periods", []) if x.get("branchKey") == main_branch(p)), None)
