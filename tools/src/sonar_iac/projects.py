"""A project file (data/projects/<team>/<KEY>.tf, one module block): read one for editing and write it back whole,
edit its maps, lists and tags over its team's values, the text of a team's _team.tf, of the applications / portfolios
that list a project, and of moved and removed blocks. Where the files are and what moves or deletes one: repository.py.

A read file keeps its expressions as references (Ref) and the generator's merge / concat with local.team as Team;
writing goes through tools/src/sonar_iac/hcl.py's writer, so issue text only ever reaches HCL as an escaped string.
Comments in a rewritten file are lost.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sonar_iac.hcl import Json, Ref, Team, block, blocks, decode, encode, string, value

VIEWS = ("applications", "portfolios")
BUILT_IN_LINK_TYPES = ("homepage", "ci", "issue", "scm", "scm_dev")
RENAME_PLAN = ("the project updated in place; its permissions, links and gate / profile associations replaced "
               "(destroyed and created again); nothing else destroyed")
FORGET_PLAN = "1 to forget, 0 to destroy in each environment: OpenTofu stops managing it, and it stays in SonarQube (delete it there if wanted)"
MOVED = "moved.tf"
RESERVED_FILES = ("terraform", "outputs", "variables", "_team", "moved")
RESERVED_TEAMS = ("applications", "portfolios", "quality_gates", "quality_profiles")
FIELDS = ["visibility", "quality_gate", "quality_profiles", "tags", "group_roles", "user_roles", "exclude_standard_groups",
          "settings", "multi_settings", "field_settings", "links", "main_branch", "new_code_period", "binding"]
ORDER = ["source", "key", "name", "conventions", *FIELDS]
ROOT_MOVED = "moved_projects.tf"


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


def team_file(team: Json) -> str:
    """The text of a folder's _team.tf."""
    return ("locals {\n  team = " + value({k: encode(v) for k, v in team.items()}, 1) + "\n}\n")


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


def drop_team_service_tag(attrs: Json, team_values: Json) -> None:
    """Before a move: resolve the tags against the old team's values and drop that team's service- tag."""
    if isinstance(tags := resolved(attrs, team_values).get("tags"), list):
        attrs["tags"] = [t for t in tags if not (str(t).startswith("service-") and t in team_values.get("tags", []))]


def project_ref(key: str) -> Ref:
    return Ref(f"var.projects[{string(key)}]")


def view_edits(data: Path, old: str, new: str | None) -> dict[Path, str]:
    """New text of every application / portfolio file listing project `old` (its other blocks kept): renamed to `new`, or dropped when new is
    None. Nothing is written."""
    out = {}
    for f in sorted(p for d in VIEWS for p in (data / d).glob("*.tf") if p.name not in ("variables.tf", "outputs.tf", "terraform.tf")):
        texts, hit = [], False
        for name, raw in blocks(f, "module"):
            attrs = {k: decode(v, f"{f}: {k}") for k, v in raw.items() if k != "__is_block__"}
            if project_ref(old) in (attrs.get("projects") or []):
                hit = True
                items = [x for x in attrs["projects"] if x != project_ref(old)] if new is None else \
                    [project_ref(new) if x == project_ref(old) else x for x in attrs["projects"]]
                attrs["projects"] = items if items or f.parent.name == "applications" else None
            texts.append(block("module", [name], [(k, encode(v)) for k, v in attrs.items()]))
        if hit:
            out[f] = "\n".join(texts)
    return out


def moved_block(old: str, new: str) -> str:
    return f"moved {{\n  from = {old}\n  to   = {new}\n}}\n"


def removed_block(address: str) -> str:
    """Forget the module at address in every environment that calls its folder: the object stays in SonarQube."""
    return f"removed {{\n  from = {address}\n  lifecycle {{\n    destroy = false\n  }}\n}}\n"


def removed_modules(path: Path) -> set[str]:
    """The module names the removed blocks in path forget: no module of the folder may take one again."""
    return set(re.findall(r"^removed \{\n  from = module\.([\w-]+)$", path.read_text(), re.M)) if path.exists() else set()


def drop_moved_from(path: Path, address: str) -> None:
    """Drop the moved blocks leaving address: a project created there makes it exist again ("Moved object still exists")."""
    if path.exists():
        text = re.sub(rf"^moved {{\n  from = {re.escape(address)}\n  to   = [^\n]+\n}}\n\n?", "", path.read_text(), flags=re.M).strip("\n")
        path.write_text(text + "\n" if text else "")


def append(path: Path, block_: str) -> None:
    """Append a moved or removed block. Earlier blocks moving away from its target (a rename back) are dropped:
    that address is in the configuration again, and OpenTofu refuses the plan ("Moved object still exists").
    Earlier blocks moving to its target are chained through its source (A -> B, C -> B becomes A -> C,
    C -> B): two blocks with one target are "Ambiguous move statements"."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(appended(path.read_text() if path.exists() else "", block_))


def appended(old: str, block_: str) -> str:
    """old (a file's text) with block_ appended, as append does."""
    to = re.search(r"^  to   = (.+)$", block_, re.M)
    frm = re.search(r"^  from = (.+)$", block_, re.M)
    if to and frm:
        old = re.sub(rf"^moved {{\n  from = {re.escape(to[1])}\n  to   = [^\n]+\n}}\n\n?", "", old, flags=re.M)
        old = re.sub(rf"^(  to   = ){re.escape(to[1])}$", lambda m: m[1] + frm[1], old, flags=re.M)
        old = old.strip("\n") + "\n" if old.strip() else ""
    return old + ("\n" if old else "") + block_
