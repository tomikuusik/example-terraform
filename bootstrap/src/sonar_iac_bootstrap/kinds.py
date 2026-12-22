"""The kinds of objects in the data besides projects and settings. Each is a command of its own that takes names."""

import json
from collections.abc import Callable
from dataclasses import dataclass

from sonar_iac_bootstrap import platform, views
from sonar_iac_bootstrap.profiles import find_quality_profiles, quality_profiles
from sonar_iac_bootstrap.sonar import Json, Sonar, log
from sonar_iac_bootstrap.write import Output


@dataclass(frozen=True)
class Kind:
    label: str
    file: str  # its name without .json is also the name of the adopt list
    find: Callable[[Sonar], Json]  # name => what the instance lists about it
    read: Callable[[Sonar, Output, Json], Json]  # the found ones => their entries in the data
    import_id: str = ""  # the field of a found one that its import needs; "" when that is the name
    by_language: bool = False  # the file has a level per language above the names

    def adopted(self, found: Json) -> dict[str, str] | list[str]:
        return {name: listed[self.import_id] for name, listed in found.items()} if self.import_id else sorted(found)

    def merge(self, old: Json, new: Json) -> Json:
        return {language: old.get(language, {}) | new.get(language, {}) for language in old | new} if self.by_language else old | new

    def count(self, data: Json) -> int:
        return sum(map(len, data.values())) if self.by_language else len(data)


KINDS = {
    "gates": Kind("quality gates", "platform/generated/quality_gates.json", platform.find_quality_gates, platform.quality_gates),
    "profiles": Kind("quality profiles", "platform/generated/quality_profiles.json", find_quality_profiles, quality_profiles,
                     import_id="key", by_language=True),
    "templates": Kind("permission templates", "platform/generated/permission_templates.json", platform.find_permission_templates, platform.permission_templates,
                      import_id="id"),
    "applications": Kind("applications", "teams/generated/applications.json", views.find_applications, views.applications),
    "portfolios": Kind("portfolios", "teams/generated/portfolios.json", views.find_portfolios, views.portfolios),
}


def run(kind: Kind, api: Sonar, out: Output, names: list[str], adopt_only: bool) -> None:
    """Without names the file and the adopt list are replaced; the named objects are added to them."""
    log(f"reading the {kind.label}")
    found = kind.find(api)
    if missing := [name for name in names if name not in found]:
        raise SystemExit(f"{kind.label} that the instance does not have, or that are built in, nothing written: {', '.join(missing)}")
    chosen = {name: found[name] for name in names or found}
    path = out.root / kind.file
    out.adopt(path.stem, kind.adopted(chosen), add=bool(names))
    if adopt_only:
        return
    data = kind.read(api, out, chosen)
    old = json.loads(path.read_text()) if names and path.is_file() else {}
    out.put(path, kind.merge(old, data), kind.label, kind.count(data))
