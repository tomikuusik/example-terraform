"""Team factoring: the values every project of a service folder shares go to its _team.tf (local.team)."""

from sonar_iac.common import Json
from sonar_iac_bootstrap.settings import Settings


class TeamFactoring:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def applies(self, folder: str, members: list[Json], joins: bool) -> bool:
        """Service folders only (not _<name>), with enough projects, and not when the projects join a folder on disk."""
        return (self.settings.factor_team_defaults and not folder.startswith("_") and not joins
                and len(members) >= self.settings.min_projects_for_team_defaults)

    def factor(self, projects: list[Json]) -> Json:
        """Values every project of the folder shares; removed from the projects."""
        team = {}
        for k in ("visibility", "quality_gate", "main_branch", "new_code_period"):
            vals = [p.get(k) for p in projects]
            if vals[0] is not None and all(v == vals[0] for v in vals):
                team[k] = vals[0]
        for k in ("quality_profiles", "group_roles", "user_roles", "settings", "multi_settings", "field_settings"):
            common = list(projects[0].get(k, {}).items())
            for p in projects[1:]:
                common = [i for i in common if i in p.get(k, {}).items()]
            if common:
                team[k] = dict(common)
        for k in ("tags", "exclude_standard_groups"):
            shared = set(projects[0].get(k, []))
            for p in projects[1:]:
                shared &= set(p.get(k, []))
            if shared:
                team[k] = sorted(shared)
        for p in projects:
            for k, v in team.items():
                if isinstance(v, dict):
                    p[k] = {x: y for x, y in p[k].items() if x not in v}
                elif isinstance(v, list):
                    p[k] = [x for x in p[k] if x not in v]
                else:
                    p.pop(k)
                if p.get(k) in ({}, []):
                    p.pop(k)
        return team
