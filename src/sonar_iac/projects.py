"""Project files (data/projects/<team>/<KEY>.tf, one module block each): read one for editing and write it back
whole, find one by key, edit the applications / portfolios that list it, moved blocks and state commands.

A read file keeps its expressions as references (Ref) and the generator's merge / concat with local.team as Team;
writing goes through src/sonar_iac/hcl.py's writer, so issue text only ever reaches HCL as an escaped string.
Comments in a rewritten file are lost.
"""

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sonar_iac.config import Config
from sonar_iac.hcl import Json, Ref, Team, block, blocks, decode, encode, ident, string, value

VIEWS = ("applications", "portfolios")
# SonarQube types a link by its lower-cased name and refuses to delete built-in types
BUILT_IN_LINK_TYPES = ("homepage", "ci", "issue", "scm", "scm_dev")
# what the plan of a key rename must show (the provider replaces what is attached to the key)
RENAME_PLAN = ("the project updated in place; its permissions, links and gate / profile associations replaced "
               "(destroyed and created again); nothing else destroyed")
MOVED = "moved.tf"
# a project file's attributes in the order the generator and the tools write them; others follow
FIELDS = ["visibility", "quality_gate", "quality_profiles", "tags", "group_roles", "user_roles", "exclude_standard_groups",
          "settings", "multi_settings", "field_settings", "links", "main_branch", "new_code_period", "binding"]
ORDER = ["source", "key", "name", "conventions", *FIELDS]
ROOT_MOVED = "moved_projects.tf"  # in each environment root: moves between team folders


def module_source(cfg: Config, folder: Path) -> str:
    """The `source` of a project file in folder: the relative path to modules/project."""
    return os.path.relpath(cfg.modules / "project", folder)


@dataclass
class Project:
    path: Path
    module: str
    attrs: Json

    @property
    def key(self) -> str:
        return str(self.attrs["key"])

    @property
    def team(self) -> str:
        return self.path.parent.name

    def write(self) -> None:
        attrs = sorted(self.attrs.items(), key=lambda kv: ORDER.index(kv[0]) if kv[0] in ORDER else len(ORDER))
        self.path.write_text(block("module", [self.module], [(k, encode(v)) for k, v in attrs]))


def read(path: Path) -> Project:
    """The file's one module block; ValueError otherwise."""
    mods = blocks(path, "module")
    if len(mods) != 1 or "key" not in mods[0][1]:
        raise ValueError(f"{path}: not a project file (one module block with a key)")
    name, attrs = mods[0]
    return Project(path, name, {k: decode(v, f"{path}: {k}") for k, v in attrs.items() if k != "__is_block__"})


def project_files(folder: Path) -> list[Path]:
    """The object files of a team folder: every .tf but the generated and the team files."""
    return sorted(f for f in folder.glob("*.tf") if f.name not in ("variables.tf", "outputs.tf", "terraform.tf", "_team.tf", MOVED))


def all_projects(projects_dir: Path) -> list[Project]:
    return [read(f) for d in sorted(projects_dir.glob("*/")) for f in project_files(d)]


def find_project(projects_dir: Path, key: str) -> Project | None:
    return next((p for p in all_projects(projects_dir) if p.key == key), None)


def team_values(folder: Path) -> Json:
    """local.team of the folder's _team.tf (decoded), {} without one."""
    f = folder / "_team.tf"
    return decode(dict(blocks(f, "locals")).get("team", {}), str(f)) if f.exists() else {}  # locals: no label, (name, value)


def team_file(team: Json) -> str:
    """The text of a folder's _team.tf."""
    return ("# Values every project of the team shares; each project file names the ones it uses.\n"
            "locals {\n  team = " + value({k: encode(v) for k, v in team.items()}, 1) + "\n}\n")


def free_module(folder: Path, key: str, but: Path | None = None) -> str:
    """ident(key), else with _2, _3 …: a module name no other file of the folder uses."""
    taken = {read(f).module for f in project_files(folder) if f != but}
    base, n = ident(key), 1
    name = base
    while name in taken:
        n += 1
        name = f"{base}_{n}"
    return name


def file_for(folder: Path, key: str) -> Path:
    """The file name of a key: ':' -> '_'; ValueError if it leaves the folder."""
    path = folder / f"{key.replace(':', '_')}.tf"
    if path.resolve().parent != folder.resolve():
        raise ValueError(f"project key {key!r} would write outside {folder}")
    return path


def put(attrs: Json, field: str, entries: dict[str, Any]) -> None:
    """Set entries in a map attribute, over the team's value when the project uses it."""
    v = attrs.get(field)
    if isinstance(v, Team):
        attrs[field] = v._replace(own=v.own | entries)
    elif v == Ref(f"local.team.{field}"):
        attrs[field] = Team("merge", field, entries)
    elif isinstance(v, dict):
        attrs[field] = v | entries
    elif v is None:
        attrs[field] = entries
    else:
        raise ValueError(f"{field} is an expression ({v}) - edit it by hand")


def own_list(attrs: Json, field: str) -> list[Any]:
    """The project's own items of a list attribute (without the team's)."""
    v = attrs.get(field)
    if isinstance(v, Team):
        return list(v.own)
    if v is None or v == Ref(f"local.team.{field}"):
        return []
    if isinstance(v, Ref):
        raise ValueError(f"{field} is an expression ({v}) - edit it by hand")
    return list(v)


def set_list(attrs: Json, field: str, items: list[Any]) -> None:
    """Replace the project's own items of a list attribute; the team's stay."""
    v = attrs.get(field)
    team = isinstance(v, Team) or v == Ref(f"local.team.{field}")
    if isinstance(v, Ref) and not team:
        raise ValueError(f"{field} is an expression ({v}) - edit it by hand")
    attrs[field] = (Team("concat", field, items) if items else Ref(f"local.team.{field}")) if team else (items or None)


def set_tag(attrs: Json, prefix: str, value: str) -> None:
    """The project's one tag <prefix><value> (sof-, service-), replacing an older one."""
    set_list(attrs, "tags", [t for t in own_list(attrs, "tags") if not str(t).startswith(prefix)] + [f"{prefix}{value}"])


def resolved(attrs: Json, team: Json) -> Json:
    """attrs with local.team taken in: what the project is without its team folder (to move it to another)."""
    out = {}
    for k, v in attrs.items():
        if v == Ref(f"local.team.{k}") and k in team:
            v = team[k]
        elif isinstance(v, Team):
            v = team.get(v.field, {} if v.fn == "merge" else []) | v.own if v.fn == "merge" else [*team.get(v.field, []), *v.own]
        out[k] = v
    return out


def compose(field: str, own: Any, team: Json) -> Any:
    """A project's value of field in a folder whose local.team is team: its own, the team's, or both (merge / concat).
    What the team already has is not repeated (a moved project brings its old team's values)."""
    if field not in team:
        return own
    shared = team[field]
    if isinstance(own, dict) and isinstance(shared, dict):
        own = {k: v for k, v in own.items() if k not in shared or shared[k] != v}
    elif isinstance(own, list) and isinstance(shared, list):
        own = [x for x in own if x not in shared]
    elif own == shared:
        own = None
    if own in (None, {}, []):
        return Ref(f"local.team.{field}")
    if isinstance(own, (dict, list)):
        return Team("merge" if isinstance(own, dict) else "concat", field, own)
    return own


def service_tag(attrs: Json, team: str) -> None:
    """A team folder s<N> is service N (the bootstrap's placement): the tag service-<N>."""
    if m := re.fullmatch(r"s(\d+)", team):
        set_tag(attrs, "service-", m[1])


def move(p: Project, folder: Path) -> Project:
    """p into another team folder (written; the old file deleted): its values with its team's taken in, composed with the
    new team's. ValueError if the key's file exists there. The environments' moved blocks: root_moves."""
    target = file_for(folder, p.key)
    if target.exists():
        raise ValueError(f"{target} already exists")
    attrs = resolved(p.attrs, team_values(p.path.parent))
    team = team_values(folder)
    new = Project(target, free_module(folder, p.key), attrs | {f: compose(f, attrs.get(f), team) for f in FIELDS if f in team or f in attrs})
    new.write()
    p.path.unlink()
    return new


def callers(cfg: Config, folder: Path) -> dict[Path, str]:
    """Environment root => the name of its module block whose source is folder (teams.tf in main, main.tf elsewhere)."""
    out = {}
    for f in sorted(cfg.environments.glob("*/*.tf")):
        for name, attrs in blocks(f, "module"):
            if isinstance(src := attrs.get("source"), str) and (f.parent / src).resolve() == folder.resolve():
                out[f.parent] = name
    return out


def root_moves(cfg: Config, old: Project, new: Project) -> tuple[list[Path], list[str]]:
    """After move(old -> new): a moved block in ROOT_MOVED of each environment that calls both team folders (a move
    between modules works only in the root). Returns (the files written, the environments that call only the old folder:
    their plan would delete the project)."""
    old_c, new_c = callers(cfg, old.path.parent), callers(cfg, new.path.parent)
    written, lost = [], []
    for env, m in sorted(old_c.items()):
        if env not in new_c:
            lost.append(env.name)
            continue
        append(env / ROOT_MOVED, moved_block(f"module.{m}.module.{old.module}", f"module.{new_c[env]}.module.{new.module}"))
        written.append(env / ROOT_MOVED)
    return written, lost


def project_ref(key: str) -> Ref:
    return Ref(f"var.projects[{string(key)}]")


def view_edits(data: Path, old: str, new: str | None) -> dict[Path, str]:
    """New text of every application / portfolio listing project `old`: renamed to `new`, or dropped when new is
    None. Nothing is written."""
    out = {}
    for f in sorted(p for d in VIEWS for p in (data / d).glob("*.tf") if p.name not in ("variables.tf", "outputs.tf", "terraform.tf")):
        for name, raw in blocks(f, "module"):
            attrs = {k: decode(v, f"{f}: {k}") for k, v in raw.items() if k != "__is_block__"}
            if project_ref(old) not in (attrs.get("projects") or []):
                continue
            items = [x for x in attrs["projects"] if x != project_ref(old)] if new is None else \
                [project_ref(new) if x == project_ref(old) else x for x in attrs["projects"]]
            attrs["projects"] = items if items or f.parent.name == "applications" else None
            out[f] = block("module", [name], [(k, encode(v)) for k, v in attrs.items()])
    return out


def moved_block(old: str, new: str) -> str:
    return f"moved {{\n  from = {old}\n  to   = {new}\n}}\n"


def team_address(team: str) -> str:
    """The module environments call a data/projects folder as (environments/main/teams.tf)."""
    return f"module.team_{ident(team)}"


def state_rm(cfg: Config, p: Project) -> str:
    """A deleted project file: prevent_destroy refuses the delete, so the state forgets it first (it stays in SonarQube)."""
    return f"tofu -chdir={cfg.environments_dir.as_posix()}/<env> state rm '{team_address(p.team)}.module.{p.module}'"


def delete(cfg: Config, p: Project) -> str:
    """Delete a project file and its key in applications / portfolios; returns the `state rm` the environments need."""
    views = view_edits(cfg.data, p.key, None)
    p.path.unlink()
    for f, text in views.items():
        f.write_text(text)
    return state_rm(cfg, p)


def append(path: Path, block_: str) -> None:
    """Append a moved block. Earlier blocks moving away from its target (a rename back) are dropped:
    that address is in the configuration again, and OpenTofu refuses the plan ("Moved object still exists").
    Earlier blocks moving to its target are chained through its source (A -> B, C -> B becomes A -> C,
    C -> B): two blocks with one target are "Ambiguous move statements"."""
    old = path.read_text() if path.exists() else ""
    to = re.search(r"^  to   = (.+)$", block_, re.M)
    frm = re.search(r"^  from = (.+)$", block_, re.M)
    if to and frm:
        old = re.sub(rf"^moved {{\n  from = {re.escape(to[1])}\n  to   = [^\n]+\n}}\n\n?", "", old, flags=re.M)
        old = re.sub(rf"^(  to   = ){re.escape(to[1])}$", lambda m: m[1] + frm[1], old, flags=re.M)
        old = old.strip("\n") + "\n" if old.strip() else ""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(old + ("\n" if old else "") + block_)
