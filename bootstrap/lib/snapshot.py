"""Reading quirks of the raw SonarQube snapshot, shared by the generate steps."""

from tools.lib.common import Json

SETTING_KINDS = {"value": "settings", "values": "multi_settings", "fieldValues": "field_settings"}


def split_settings(entries: list[Json]) -> tuple[dict[str, Json], list[str]]:
    """settings/values entries -> ({"settings" | "multi_settings" | "field_settings": {key: value}}, keys of
    entries with none of value / values / fieldValues)."""
    out: dict[str, Json] = {}
    unknown = []
    for s in entries:
        field = next((f for f in SETTING_KINDS if f in s), None)
        if field is None:
            unknown.append(s["key"])
        else:
            out.setdefault(SETTING_KINDS[field], {})[s["key"]] = s[field]
    return out, unknown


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
