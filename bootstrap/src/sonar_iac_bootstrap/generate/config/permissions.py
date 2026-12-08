"""Permission sets: a name for each combination of project permissions the instance grants."""

from collections.abc import Iterable

IMPLICIT_PUBLIC = {"user", "codeviewer"}
# SonarQube 26.11 also lists architectureadmin, but its permissions API never grants it
PROJECT_PERMISSIONS = ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"]
PROJECT_UNLISTED = {"architectureadmin"}


class PermissionSets:
    """The named sets of the settings, plus set-<permissions> for every other combination a project or the
    template uses: permission_sets of the platform data."""

    def __init__(self, names: dict[str, list[str]]) -> None:
        self.sets = {name: sorted(p) for name, p in names.items()}

    def name(self, perms: Iterable[str]) -> str:
        perms = sorted(set(perms) & set(PROJECT_PERMISSIONS))  # architectureadmin: listed, never granted
        if not perms:
            raise ValueError("a permission set needs a permission SonarQube grants")
        for name, p in self.sets.items():
            if p == perms:
                return name
        name = "set-" + "-".join(perms)
        self.sets[name] = perms
        return name
