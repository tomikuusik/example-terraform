"""The raw SonarQube snapshot (what fetch-sonarqube saved): its files, the lookups the generate steps share, and
its reading quirks."""

import json
from datetime import datetime, timezone
from functools import cached_property
from pathlib import Path
from typing import Any

from sonar_iac.common import Json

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


class Snapshot:
    """The snapshot's files by name ("projects.json" ...), with the indexes that answer `does this object exist`."""

    def __init__(self, files: Json) -> None:
        self.files = files

    @classmethod
    def load(cls, folder: Path) -> "Snapshot":
        return cls({f.name: json.loads(f.read_text()) for f in folder.glob("*.json")})

    def __getitem__(self, name: str) -> Any:
        return self.files[name]

    def get(self, name: str, default: Any = None) -> Any:
        return self.files.get(name, default)

    @cached_property
    def now(self) -> datetime:
        """When the snapshot was fetched: ages are counted from it, so a later generate places a project the same."""
        fetched = self.files["instance.json"].get("fetched_at")
        return datetime.fromisoformat(fetched) if fetched else datetime.now(timezone.utc)

    @cached_property
    def projects(self) -> dict[str, Json]:
        return {p["key"]: p for p in self.files["projects.json"]}

    @cached_property
    def gates(self) -> set[str]:
        return {g["name"] for g in self.files["quality_gates.json"]}

    @cached_property
    def profiles(self) -> dict[tuple[str, str], str]:
        """(name, language) => the profile's key."""
        return {(p["name"], p["language"]): p["key"] for p in self.files["quality_profiles.json"]}

    @cached_property
    def templates(self) -> dict[str, str]:
        """Permission template name => its ID."""
        return {t["name"]: t["id"] for t in self.files["permissions.json"]["templates"]}

    @cached_property
    def settings(self) -> set[str]:
        """Keys of the global settings set on the instance."""
        return {s["key"] for s in self.files["instance.json"]["settings"] if not s.get("inherited")}

    @cached_property
    def secured(self) -> set[str]:
        return set(self.files["instance.json"].get("secured_set", []))

    @cached_property
    def alm(self) -> set[str]:
        """Keys of the DevOps integrations, any platform."""
        return {a["key"] for items in self.files["alm.json"].values() for a in items}

    @cached_property
    def views(self) -> set[str]:
        """Keys of the applications and portfolios."""
        return {v["key"] for v in self.files.get("applications.json", []) + self.files.get("portfolios.json", [])}
