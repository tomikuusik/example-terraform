"""The repository the tools work in, as three objects:

  Repository    the configuration's paths, the environments and their platform data, the environments' moved blocks
  ProjectStore  the project files under one projects folder: find, read, write, new, move, delete
  TeamFolder    one folder of project files: its _team.tf, its files and their names

A tool gets a Repository and asks it; no tool builds a path of its own.
"""

import os
import re
from pathlib import Path

from sonar_iac.common import Json
from sonar_iac.config import Config
from sonar_iac.hcl import Ref, blocks, decode, ident, locals_value
from sonar_iac.platform import KEY_PATTERN, RULES_FILE, UNMANAGED, environments, load_platform
from sonar_iac.platform import read as read_json
from sonar_iac.projects import (
    FIELDS,
    MOVED,
    RESERVED_FILES,
    ROOT_MOVED,
    Project,
    append,
    compose,
    drop_moved_from,
    moved_block,
    read,
    removed_block,
    removed_modules,
    resolved,
    team_file,
    view_edits,
)

GENERATED = ("variables.tf", "outputs.tf", "terraform.tf")
TEAM_FILE = "_team.tf"


class TeamFolder:
    """data/projects/<team> or environments/<env>/projects/<team>: one module the environments call."""

    def __init__(self, path: Path) -> None:
        self.path = path

    @property
    def name(self) -> str:
        return self.path.name

    @property
    def team_file(self) -> Path:
        return self.path / TEAM_FILE

    def exists(self) -> bool:
        return self.path.is_dir()

    def values(self) -> Json:
        """local.team of the folder's _team.tf (decoded), {} without one."""
        f = self.team_file
        return decode(dict(blocks(f, "locals")).get("team", {}), str(f)) if f.exists() else {}

    def create(self, values: Json) -> Path:
        """The folder with its _team.tf; the file written."""
        self.path.mkdir(parents=True)
        self.team_file.write_text(team_file(values))
        return self.team_file

    def project_files(self) -> list[Path]:
        """The object files: every .tf but the generated and the team files."""
        return sorted(f for f in self.path.glob("*.tf") if f.name not in (*GENERATED, TEAM_FILE, MOVED))

    def projects(self) -> list[Project]:
        return [read(f) for f in self.project_files()]

    @property
    def moved_file(self) -> Path:
        return self.path / MOVED

    def free_module(self, key: str, but: Path | None = None) -> str:
        """ident(key), else with _2, _3 …: a module name no other file of the folder uses and no removed block forgets."""
        taken = {m for f in self.project_files() if f != but for m in re.findall(r'^module\s+"([^"]+)"', f.read_text(), re.M)} | removed_modules(self.moved_file)
        base, n = ident(key), 1
        name = base
        while name in taken:
            n += 1
            name = f"{base}_{n}"
        return name

    def file_for(self, key: str) -> Path:
        """The file name of a key: ':' -> '_'; ValueError if it leaves the folder or is a generated file's name."""
        stem = key.replace(":", "_")
        if stem in RESERVED_FILES:
            raise ValueError(f"project key {key!r} is reserved: its file would be {stem}.tf, a generated or team file")
        path = self.path / f"{stem}.tf"
        if path.resolve().parent != self.path.resolve():
            raise ValueError(f"project key {key!r} would write outside {self.path}")
        return path

    def holds(self, p: Project) -> bool:
        return p.path.parent.resolve() == self.path.resolve()


class ProjectStore:
    """The project files under one projects folder (data/projects; an environment's own projects/)."""

    def __init__(self, cfg: Config, directory: Path | None = None) -> None:
        self.cfg, self.dir = cfg, directory or cfg.projects

    def team(self, name: str) -> TeamFolder:
        return TeamFolder(self.dir / name)

    def teams(self) -> list[TeamFolder]:
        return [TeamFolder(d) for d in sorted(self.dir.glob("*/")) if d.is_dir()]

    def all(self) -> list[Project]:
        return [p for t in self.teams() for p in t.projects()]

    def find(self, key: str) -> Project | None:
        return next((p for p in self.all() if p.key == key), None)

    def read(self, path: Path) -> Project:
        return read(path)

    def write(self, p: Project) -> None:
        p.write()

    def new(self, team: TeamFolder, key: str) -> Project:
        """A project of the team, not written yet: it follows the conventions and uses every value the team shares.
        ValueError if the key's file would leave the folder."""
        source = Path(os.path.relpath(self.cfg.modules / "project", team.path)).as_posix()
        return Project(team.file_for(key), team.free_module(key), {"source": source, "key": key, "conventions": Ref("var.conventions")}
                       | {f: Ref(f"local.team.{f}") for f in FIELDS if f in team.values()})

    def move(self, p: Project, team: TeamFolder) -> Project:
        """p into another team folder (written; the old file deleted): its values with its team's taken in, composed
        with the new team's. ValueError if the key's file exists there. The environments' moved blocks:
        Repository.root_moves."""
        target = team.file_for(p.key)
        if target.exists():
            raise ValueError(f"{target} already exists")
        attrs = resolved(p.attrs, TeamFolder(p.path.parent).values())
        shared = team.values()
        new = Project(target, team.free_module(p.key), attrs | {f: compose(f, attrs.get(f), shared) for f in FIELDS if f in shared or f in attrs})
        drop_moved_from(team.moved_file, f"module.{new.module}")
        new.write()
        p.path.unlink()
        return new

    def delete(self, p: Project) -> Path:
        """Delete a project file and its key in applications / portfolios, and forget it: a removed block in its team
        folder's moved.tf, which every environment's plan shows as a forget (the project stays in SonarQube). Returns
        that file."""
        views = view_edits(self.cfg.data, p.key, None)
        p.path.unlink()
        for f, text in views.items():
            f.write_text(text)
        moved = TeamFolder(p.path.parent).moved_file
        append(moved, removed_block(f"module.{p.module}"))
        return moved


class Repository:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.projects = ProjectStore(cfg)

    @property
    def root(self) -> Path:
        return self.cfg.root

    def stores(self) -> list[ProjectStore]:
        """data/projects and every environment's extra project folder."""
        return [self.projects, *(ProjectStore(self.cfg, d) for d in sorted(self.cfg.environments.glob("*/projects")) if d.is_dir())]

    def team_folders(self) -> list[TeamFolder]:
        """Every team folder: data/projects/<team> and environments/<env>/projects/<team>."""
        return sorted((t for s in self.stores() for t in s.teams()), key=lambda t: t.path)

    def environments(self) -> list[str]:
        """The environments CI applies."""
        return environments(self.cfg)

    def sharing(self) -> list[Path]:
        """The roots that run every data/projects folder: the main environment, and each one with a teams.tf (it
        asks for the same data by having the file). Their teams.tf is generated."""
        return [d for d in sorted(self.cfg.environments.glob("*/")) if d.is_dir() and (d == self.cfg.main or (d / "teams.tf").exists())]

    def own(self, env: Path) -> ProjectStore:
        """An environment root's own team folders (its projects/)."""
        return ProjectStore(self.cfg, env / "projects")

    def unmanaged(self) -> dict[Path, dict[str, Json]]:
        """Environment root => its catch-all map (var.unmanaged in unmanaged.auto.tfvars.json), for each root with the file."""
        return {f.parent: read_json(f).get("unmanaged", {}) for f in sorted(self.cfg.environments.glob(f"*/{UNMANAGED}"))}

    def platform(self, env: str | None = None) -> Json:
        """The platform data of an environment (the main one by default): the base with its own file over it."""
        return load_platform(self.cfg, env or self.cfg.main_environment)

    def unmanaged_rules(self, env: str) -> Json:
        """What the environment's catch-all gives every project: local.unmanaged_rules of its unmanaged_rules.tf; {} without."""
        return locals_value(self.cfg.environment(env) / RULES_FILE, "unmanaged_rules") or {}

    def key_patterns(self) -> dict[str, str]:
        """Each CI environment's project_key_pattern, as its root resolves it."""
        return {e: self.platform(e).get("project_key_pattern", KEY_PATTERN) for e in self.environments()}

    def view_edits(self, old: str, new: str | None) -> dict[Path, str]:
        """New text of every application / portfolio listing project `old` (projects.view_edits)."""
        return view_edits(self.cfg.data, old, new)

    def callers(self, folder: Path) -> dict[Path, str]:
        """Environment root => the name of its module block whose source is folder (teams.tf in main, main.tf elsewhere)."""
        out = {}
        for f in sorted(f for f in self.cfg.environments.glob("*/*.tf") if f.name != ROOT_MOVED):
            for name, attrs in blocks(f, "module"):
                if isinstance(src := attrs.get("source"), str) and (f.parent / src).resolve() == folder.resolve():
                    out[f.parent] = name
        return out

    def root_moves(self, old: Project, new: Project) -> tuple[list[Path], list[str]]:
        """After a move (old -> new): a moved block in ROOT_MOVED of each environment that calls both team folders (a
        move between modules works only in the root). Returns (the files written, the environments that call only the
        old folder: their plan would delete the project)."""
        old_c, new_c = self.callers(old.path.parent), self.callers(new.path.parent)
        written, lost = [], []
        for env, m in sorted(old_c.items()):
            if env not in new_c:
                lost.append(env.name)
                continue
            append(env / ROOT_MOVED, moved_block(f"module.{m}.module.{old.module}", f"module.{new_c[env]}.module.{new.module}"))
            written.append(env / ROOT_MOVED)
        return written, lost
