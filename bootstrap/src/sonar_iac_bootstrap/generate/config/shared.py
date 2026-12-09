"""What data/ already defines, for a run into an environment's own folders (generate-config --into, SQ-159): the
gates and profiles its projects refer to by module, and the projects, teams and views (applications, portfolios) they
must not repeat."""

from dataclasses import dataclass
from pathlib import PurePosixPath

from sonar_iac.common import Json
from sonar_iac.config import Config
from sonar_iac.hcl import modules
from sonar_iac.repository import ProjectStore


@dataclass(frozen=True)
class Shared:
    gates: dict[str, str]
    profiles: dict[tuple[str, str], str]
    keys: set[str]
    teams: set[str]
    views: set[str]

    @classmethod
    def from_disk(cls, cfg: Config) -> "Shared":
        store = ProjectStore(cfg)
        return cls({a["name"]: m for m, a in modules(cfg.data / "quality_gates").items()},
                   {(a["language"], a["name"]): m for m, a in modules(cfg.data / "quality_profiles").items()},
                   {p.key for p in store.all()}, {t.name for t in store.teams()},
                   {a["key"] for k in ("applications", "portfolios") for a in modules(cfg.data / k).values() if "key" in a})

    def own_views(self, model: dict[str, Json]) -> set[str]:
        """The model's views (paths) that go to the environment's own folders (SQ-171): not in data/ yet, and naming a
        project or an application data/ does not define."""
        return {p for p, d in model.items() if p.startswith(("data/applications/", "data/portfolios/")) and PurePosixPath(p).stem not in self.views
                and not (set(d.get("projects", [])) <= self.keys and set(d.get("applications", [])) <= self.views)}

    def refusal(self, p: Json, folder: str, gates: dict[str, str], profiles: dict[tuple[str, str], str]) -> str:
        """Why the project cannot go to its own folder, "" if it can: its team is in data/projects, or it names a gate or
        profile that the run manages and data/ does not define."""
        if folder in self.teams:
            return f"team {folder} is in data/projects: add the project there"
        gate = p["quality_gate"]
        missing = [f"gate '{gate['name']}'"] if not gate.get("default") and gate["name"] in gates and gate["name"] not in self.gates else []
        missing += [f"profile '{x['name']}' ({x['language']})" for x in p["quality_profiles"]
                    if not x["isDefault"] and (x["language"], x["name"]) in profiles and (x["language"], x["name"]) not in self.profiles]
        return f"{', '.join(missing)} not in data/" if missing else ""

    def modules_of(self, model: dict[str, Json]) -> tuple[dict[str, str], dict[tuple[str, str], str]]:
        """The run's gate slugs and (language, profile slug) => the module of data/ with the same name."""
        gates = {PurePosixPath(p).stem: self.gates[d["name"]] for p, d in model.items() if p.startswith("data/quality_gates/") and d["name"] in self.gates}
        profiles = {(d["language"], PurePosixPath(p).stem): self.profiles[(d["language"], d["name"])] for p, d in model.items()
                    if p.startswith("data/quality_profiles/") and (d["language"], d["name"]) in self.profiles}
        return gates, profiles
