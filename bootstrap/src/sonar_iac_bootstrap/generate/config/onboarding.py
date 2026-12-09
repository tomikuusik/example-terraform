"""Onboarding selection (staged onboarding, SQ-83): which projects a run writes, given what is on disk already."""

from dataclasses import dataclass, field
from enum import Enum

from sonar_iac.common import Json
from sonar_iac.hcl import ident
from sonar_iac.projects import removed_modules
from sonar_iac.repository import ProjectStore


class Choice(Enum):
    KEEP = "on disk, not rewritten"
    WAIT = "not on disk, not asked for"
    WRITE = "written by this run"


@dataclass
class Onboarding:
    onboarded: dict[str, tuple[str, str]] = field(default_factory=dict)
    onboard: set[str] | None = None
    force: bool = True
    removed: dict[str, set[str]] = field(default_factory=dict)

    @classmethod
    def from_disk(cls, store: ProjectStore, onboard: str | None, force: bool) -> "Onboarding":
        """onboard: the --onboard text - names separated by spaces or commas, `none`, or None for every project."""
        wanted = None if onboard is None else set() if onboard.strip() == "none" else set(onboard.replace(",", " ").split())
        removed = {t.path.name: r for t in store.teams() if (r := removed_modules(t.moved_file))}
        return cls({p.key: (p.team, p.module) for p in store.all()}, wanted, force, removed)

    def folder_of(self, key: str) -> str | None:
        """The folder a project has on disk: it keeps it, whatever the placement says now."""
        return self.onboarded[key][0] if key in self.onboarded else None

    def choose(self, key: str, folder: str) -> Choice:
        if key in self.onboarded:
            return Choice.WRITE if self.force else Choice.KEEP
        if self.onboard is not None and not {key, folder} & self.onboard:
            return Choice.WAIT
        return Choice.WRITE

    def unknown(self, known: set[str]) -> list[str]:
        """What --onboard names that is neither a folder nor a project key."""
        return sorted((self.onboard or set()) - known)

    def joins(self, folder: str) -> bool:
        """The run adds projects to a folder on disk without rewriting it: they keep their own values in full."""
        return folder in {f for f, _ in self.onboarded.values()} and not self.force

    def name_members(self, folder: str, members: list[Json]) -> None:
        """Give a module name the folder does not use: to each joining project, and to any project whose name a removed block forgets."""
        joins = self.joins(folder)
        taken = {m for f, m in self.onboarded.values() if f == folder} | self.removed.get(folder, set())
        for p in members:
            base = ident(p["key"])
            if not joins and base not in taken:
                continue
            n, p["module"] = 1, base
            while p["module"] in taken:
                n += 1
                p["module"] = f"{base}_{n}"
            taken.add(p["module"])
