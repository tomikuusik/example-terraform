"""The generator: the snapshot through its parts, in order, into the model, the platform data and the report.

  PlatformMapper   gates, profiles, integrations, settings, the default template, views
  Placement        the folder of each project
  Onboarding       which projects this run writes
  ProjectMapper    each project's data
  TeamFactoring    the values a service folder's projects share
  Shared           with --into: what data/ defines, which the environment's own folders refer to or leave out

Each part gets what it needs when it is built; none knows the others. hcl.py renders the result, write.py writes it.
"""

import sys
from collections import Counter
from dataclasses import dataclass

from sonar_iac.common import Json
from sonar_iac_bootstrap.generate.config.model import Model, Report
from sonar_iac_bootstrap.generate.config.onboarding import Choice, Onboarding
from sonar_iac_bootstrap.generate.config.permissions import PermissionSets
from sonar_iac_bootstrap.generate.config.placement import CLEANUP, CONFLICT, UNOWNED, Placement
from sonar_iac_bootstrap.generate.config.platform import Conventions, PlatformMapper
from sonar_iac_bootstrap.generate.config.projects import ProjectMapper
from sonar_iac_bootstrap.generate.config.shared import Shared
from sonar_iac_bootstrap.generate.config.teams import TeamFactoring
from sonar_iac_bootstrap.lib.snapshot import Snapshot
from sonar_iac_bootstrap.settings import Settings

VIEWS_WAITING = "Views waiting for projects (onboard them, then generate again)"


@dataclass
class Generated:
    model: dict[str, Json]
    tfvars: Json
    report: Report


class Generator:
    def __init__(self, snap: Snapshot, settings: Settings, properties: Json | None = None, onboarding: Onboarding | None = None,
                 shared: Shared | None = None) -> None:
        self.snap, self.settings, self.properties, self.shared = snap, settings, properties or {}, shared
        self.onboarding = onboarding or Onboarding()
        self.model, self.report = Model(), Report()
        self.sets = PermissionSets(settings.permission_set_names)
        self.platform = PlatformMapper(snap, settings, self.model, self.report, self.sets)
        self.placement = Placement(settings, self.properties, snap.now)
        self.projects = ProjectMapper(snap, settings, self.properties, self.report, self.sets)
        self.teams = TeamFactoring(settings)

    def run(self) -> Generated:
        gates = self.platform.gates()
        profiles = self.platform.profiles()
        instance = {"alm": self.platform.alm()} | self.platform.instance()
        conventions = self.platform.conventions()

        if unreadable := self.snap.get("unreadable.json", []):
            sys.exit(f"{len(unreadable)} project(s) the token cannot read ({', '.join(unreadable[:5])}, ...): "
                     "give it Browse on every project and fetch again")
        if bad := self.snap.get("unreadable_bindings.json", {}):
            sys.exit(f"{len(bad)} project binding(s) the token cannot read ({', '.join(f'{k}: {v}' for k, v in list(bad.items())[:3])}, ...): "
                     "use an admin's user token and fetch again (bootstrap/README.md, Troubleshooting)")
        folders = self.select(gates, profiles, conventions)
        self.emit(folders)
        self.report.note("Folders", f"{len(folders.get(CLEANUP, []))} in {CLEANUP}, {len(folders.get(CONFLICT, []))} in {CONFLICT}, {len(folders.get(UNOWNED, []))} in {UNOWNED}, "
                         f"{sum(len(v) for k, v in folders.items() if not k.startswith('_'))} in {sum(1 for k in folders if not k.startswith('_'))} service folders")

        self.platform.views()
        self.views_wait({p["key"] for ms in folders.values() for p in ms} | set(self.onboarding.onboarded) | (self.shared.keys if self.shared else set()))
        host = self.snap["instance.json"].get("host")
        tfvars = ({"sonar_host": host} if host else {}) | {
            "permission_template_name": conventions.template,
            "permission_sets": dict(sorted(self.sets.sets.items())),
            "standard_groups": conventions.standard,
            "standard_tags": self.settings.standard_tags,
            "project_key_pattern": self.settings.project_key_pattern,
        } | instance
        return Generated(self.model.files, tfvars, self.report)

    def select(self, gates: dict[str, str], profiles: dict[tuple[str, str], str], conventions: Conventions) -> dict[str, list[Json]]:
        """Folder => the data of the projects this run writes there. A project on disk keeps its folder."""
        folders: dict[str, list[Json]] = {}
        waiting: Counter[str] = Counter()
        known: set[str] = set()
        for p in sorted(self.snap["projects.json"], key=lambda x: x["key"]):
            key = p["key"]
            on_disk = self.onboarding.folder_of(key)
            name, reason = (on_disk, "") if on_disk is not None else self.placement.of(p)
            known |= {key, name}
            if self.shared and key in self.shared.keys:
                continue
            choice = self.onboarding.choose(key, name)
            if choice is Choice.KEEP:
                continue
            if choice is Choice.WAIT:
                waiting[name] += 1
                continue
            if self.shared and (why := self.shared.refusal(p, name, gates, profiles)):
                self.report.note("Not written (fix data/, then generate again)", f"{key}: {why}")
                continue
            if reason:
                self.report.note(f"Folder {name}", f"{key}: {reason}")
            folders.setdefault(name, []).append(self.projects.map(p, gates, profiles, conventions))
        if unknown := self.onboarding.unknown(known):
            sys.exit(f"ONBOARD: no project or folder {', '.join(unknown)} (a folder name such as s42 or _unowned, or a project key)")
        for name, n in sorted(waiting.items()):
            self.report.note("Not onboarded yet (ONBOARD=<folder or key> adds them)", f"{name}: {n} project(s)")
        return folders

    def emit(self, folders: dict[str, list[Json]]) -> None:
        """Each folder's team values and projects into the model."""
        for name, members in sorted(folders.items()):
            joins = self.onboarding.joins(name)
            self.onboarding.name_members(name, members)
            self.model.emit(f"data/projects/{name}/_team.yml", self.teams.factor(members) if self.teams.applies(name, members, joins) else {})
            for p in members:
                base = f"data/projects/{name}/{p['key'].replace(':', '_')}"
                path = self.model.free(base, "__")
                if path != f"{base}.yaml":
                    self.report.note("File names", f"{p['key']}: {path} ({base}.yaml is taken by another key)")
                self.model.emit(path, p)

    def views_wait(self, managed: set[str]) -> None:
        """Drop the applications and portfolios that refer to a project not onboarded yet (var.projects would fail)."""
        files = self.model.files
        apps = {k for k in files if k.startswith("data/applications/")}
        for path in sorted(apps) + sorted(k for k in files if k.startswith("data/portfolios/")):
            d = files[path]
            missing = sorted(set(d.get("projects", [])) - managed) + sorted(a for a in d.get("applications", []) if f"data/applications/{a}.yaml" not in files)
            if missing:
                del files[path]
                self.report.note(VIEWS_WAITING, f"{path.split('/')[1][:-1]} {path.rsplit('/', 1)[1][:-5]}: {', '.join(missing[:5])}"
                                 + (f" and {len(missing) - 5} more" if len(missing) > 5 else ""))
