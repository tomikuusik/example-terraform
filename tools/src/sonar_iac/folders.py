"""Write the generated files of every data folder from its object files (SQ-77): variables.tf, outputs.tf,
terraform.tf, and each sharing environment's teams.tf (one module per data/projects folder and per folder of its
own projects/). Run it after adding, renaming or deleting an object file or a team folder; the bootstrap writes the
same files.

  uv run sonar-iac folders           # (re)write the files
  uv run sonar-iac folders --check   # exit 1 if any is stale (bin/check)

Folders: data/quality_gates, data/quality_profiles, data/applications, data/portfolios, data/projects/<team>,
environments/<env>/projects/<team>, environments/<env>/applications and portfolios (SQ-171; a sharing root's teams.tf
calls them as module.own_applications and module.own_portfolios). teams.tf is kept in the main
environment and in every environment that has one (`test`: the same data, another instance); an environment without
one calls the folders it manages in its main.tf.
A team in both data/projects and an environment's own projects/ fails.

A key a root's catch-all map (unmanaged.auto.tfvars.json) holds and a team folder that root runs defines leaves the
map, and its moves from module.unmanaged into the team's module are appended to the root's moved_unmanaged.tf (SQ-170):
the project; the grant of each group of the root's unmanaged_rules.tf the definition grants; the gate association when
the rules and the definition both set a gate. The rest of the catch-all is destroyed: SonarQube resets it. Moves
already applied stay in the file.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

from sonar_iac.command import Command
from sonar_iac.config import Config
from sonar_iac.hcl import Json, Ref, block, ident, literal, modules, string
from sonar_iac.platform import UNMANAGED
from sonar_iac.projects import Project, appended, moved_block, resolved
from sonar_iac.repository import Repository, TeamFolder

PROVIDER = '''terraform {
  required_version = "~> 1.13"

  required_providers {
    sonarqube = {
      source  = "jdamata/sonarqube"
      version = "= 0.16.30"
    }
  }
}
'''
DESCRIPTIONS = {
    "gates": "module.gates.all: gate module name => gate (name).",
    "profiles": "module.profiles.all: profile module name => profile (name).",
    "conventions": "module.platform.conventions: what every project follows.",
    "projects": "Project key => key of the created project (the teams' projects outputs).",
    "applications": "Application key => key of the created application (module.applications.all).",
}
VIEWS = {"applications": ("projects",), "portfolios": ("projects", "applications")}
TEAMS = "teams.tf"
MOVED_UNMANAGED = "moved_unmanaged.tf"
CATCH_ALL = "module.unmanaged"
KINDS = ("quality_gates", "quality_profiles", "applications", "portfolios")


def variables(*names: str) -> str:
    return "\n".join(block("variable", [n], [("type", Ref("any")), ("description", DESCRIPTIONS[n])]) for n in sorted(names))


def output(name: str, description: str, value: Json) -> str:
    return block("output", [name], [("description", description), ("value", value)])


def keyed(mods: dict[str, Json], where: str) -> dict[str, str]:
    """Object key (the module's key attribute) => module name."""
    if missing := sorted(m for m, a in mods.items() if "key" not in a):
        raise ValueError(f"{where}: module {', '.join(missing)} has no key")
    return {literal(a["key"], f"{where}/{m}.key"): m for m, a in sorted(mods.items())}


def folder_files(rel: str, mods: dict[str, Json]) -> dict[str, str]:
    """rel's generated files from its module blocks; rel is data/<kind> or …/projects/<team>."""
    out = {f"{rel}/terraform.tf": PROVIDER}
    kind = rel.split("/")[-1]
    if kind in ("quality_gates", "quality_profiles"):
        what = "Gate" if kind == "quality_gates" else "Profile"
        out[f"{rel}/outputs.tf"] = output("all", f"{what} module name => {what.lower()} (name).", {Ref(m): Ref(f"module.{m}") for m in sorted(mods)})
    elif kind in VIEWS:
        out[f"{rel}/variables.tf"] = variables(*VIEWS[kind])
        what = kind[:-1]
        out[f"{rel}/outputs.tf"] = output("all", f"{what.capitalize()} key => key of the created {what}.",
                                    {k: Ref(f"module.{m}.key") for k, m in keyed(mods, rel).items()})
    else:
        keys = keyed(mods, rel)
        out[f"{rel}/variables.tf"] = variables("gates", "profiles", "conventions")
        out[f"{rel}/outputs.tf"] = output("projects", "Project key => key of the created project.", {k: Ref(f"module.{m}.key") for k, m in keys.items()}) \
            + "\n" + output("resolved", "Project key => what the conventions made of it (tags, permissions).", {k: Ref(f"module.{m}.resolved") for k, m in keys.items()})
    return out


def teams(sources: dict[str, str], views: tuple[str, ...] = ()) -> str:
    """A sharing root's teams.tf: one module per team folder it runs (team => source from the root module), and their
    projects merged; a module per view folder of its own (views: "applications", "portfolios"), reading the projects
    and the catch-all's (local.view_projects, unmanaged.tf)."""
    names = sorted(sources)
    blocks = [block("module", [f"team_{ident(t)}"], [
        ("source", sources[t]), ("gates", Ref("module.gates.all")), ("profiles", Ref("module.profiles.all")),
        ("conventions", Ref("module.platform.conventions")), ("depends_on", Ref("[module.platform]"))]) for t in names]
    apps = "merge(module.applications.all, module.own_applications.all)" if "applications" in views else "module.applications.all"
    blocks += [block("module", [f"own_{k}"], [("source", f"./{k}"), ("projects", Ref("local.view_projects")),
                                               ("applications", Ref(apps) if k == "portfolios" else None)]) for k in VIEWS if k in views]
    merged = lambda out: "merge(" + ", ".join(f"module.team_{ident(t)}.{out}" for t in names) + ")" if names else "{}"
    locals_ = "locals {\n  projects = " + merged("projects") + "\n  resolved = " + merged("resolved") + "\n}\n"
    return "\n".join([*blocks, locals_])


def check_unique_keys(repo: Repository) -> None:
    """ValueError naming the files when a project key is used twice, in one team folder or across folders."""
    files: dict[str, list[str]] = {}
    for t in repo.team_folders():
        for p in t.projects():
            files.setdefault(p.key, []).append(p.path.relative_to(repo.root).as_posix())
    if dup := {k: f for k, f in sorted(files.items()) if len(f) > 1}:
        raise ValueError("; ".join(f"project key {k!r} is in {', '.join(f)}" for k, f in dup.items()))


def all_files(repo: Repository) -> dict[str, str]:
    """Every generated file of the repository (path from its root => text), from the object files on disk."""
    cfg = repo.cfg
    check_unique_keys(repo)
    out: dict[str, str] = {}
    for d in [*(cfg.data / k for k in KINDS), *(t.path for t in repo.team_folders()), *(d for k in VIEWS for d in sorted(cfg.environments.glob(f"*/{k}")))]:
        if d.is_dir():
            out |= folder_files(d.relative_to(cfg.root).as_posix(), modules(d))
    out |= catch_all(repo)
    for env in repo.sharing():
        out[(env / TEAMS).relative_to(cfg.root).as_posix()] = teams(team_sources(repo, env), tuple(k for k in VIEWS if (env / k).is_dir()))
    return out


def team_sources(repo: Repository, env: Path) -> dict[str, str]:
    """The team folders a sharing root runs (team => source): every data/projects folder and the root's own
    projects/<team>. ValueError when a team is in both."""
    shared = {t.name: Path(os.path.relpath(t.path, env)).as_posix() for t in repo.projects.teams()}
    own = {t.name: f"./projects/{t.name}" for t in repo.own(env).teams()}
    if both := sorted(shared.keys() & own.keys()):
        rel = env.relative_to(repo.root).as_posix()
        raise ValueError("; ".join(f"team {t!r} is in {repo.cfg.projects.relative_to(repo.root).as_posix()}/{t} and in {rel}/projects/{t}: "
                                   f"both would be module team_{ident(t)} - promote or rename one" for t in both))
    return shared | own


def defined_in_maps(repo: Repository) -> dict[Path, list[Project]]:
    """Environment root => the projects a team folder it runs defines whose key is also in its catch-all map."""
    sharing = repo.sharing()
    out = {}
    for env, keys in repo.unmanaged().items():
        stores = [repo.own(env), *([repo.projects] if env in sharing else [])]
        if found := [p for s in stores for p in s.all() if p.key in keys]:
            out[env] = found
    return out


def granted(attrs: Json, conventions: Json) -> set[str]:
    """The groups a resolved definition grants, as modules/project computes local.group_permissions."""
    roles = attrs.get("group_roles") or {}
    if not isinstance(roles, dict):
        raise ValueError(f"group_roles is an expression ({roles}) - move it out of the catch-all by hand")
    unlisted = {"architectureadmin", *(("codeviewer", "user") if attrs.get("visibility", "private") == "public" else ())}
    excluded = attrs.get("exclude_standard_groups") or []
    sets = conventions.get("permission_sets", {})
    return {g for g, s in (conventions.get("standard_groups", {}) | roles).items() if g not in excluded and set(sets.get(s, [])) - unlisted}


def moves(p: Project, team: Json, module: str, rules: Json, conventions: Json) -> list[str]:
    """The moved blocks of one project from the catch-all to module.<module>.module.<its module>: the project; the grant
    of each group of the rules the definition grants; the gate when the rules and the definition both set one."""
    attrs, key, to = resolved(p.attrs, team), p.key, f"module.{module}.module.{p.module}"
    out = [moved_block(f"{CATCH_ALL}.sonarqube_project.this[{string(key)}]", f"{to}.sonarqube_project.this")]
    for g in sorted(set(rules.get("group_permissions") or {}) & granted(attrs, conventions)):
        out.append(moved_block(f"{CATCH_ALL}.sonarqube_permissions.groups[{string(f'{key}/{g}')}]", f"{to}.sonarqube_permissions.groups[{string(g)}]"))
    if rules.get("quality_gate") and attrs.get("quality_gate") is not None:
        out.append(moved_block(f"{CATCH_ALL}.sonarqube_qualitygate_project_association.this[{string(key)}]",
                               f"{to}.sonarqube_qualitygate_project_association.this[0]"))
    return out


def root_moves(repo: Repository, env: Path, found: list[Project]) -> list[str]:
    """The moved blocks of env's root for the projects found (each in a team folder env runs, module team_<folder>).
    ValueError when one cannot be computed."""
    platform = repo.platform(env.name)
    rules = repo.unmanaged_rules(env.name)
    return [b for p in found for b in moves(p, TeamFolder(p.path.parent).values(), f"team_{ident(p.path.parent.name)}", rules, platform)]


def unmanaged_text(entries: dict[str, Json]) -> str:
    return json.dumps({"unmanaged": entries}, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def write_unmanaged(env: Path, entries: dict[str, Json]) -> None:
    """Write an environment's catch-all map, keys sorted."""
    (env / UNMANAGED).write_text(unmanaged_text(entries))


def catch_all(repo: Repository) -> dict[str, str]:
    """The catch-all files that change (path from the root => text): each root's map without the keys a team folder it
    runs defines, and its moved_unmanaged.tf with their moves appended. Moves already there stay, but for a key that is
    in the map again (OpenTofu refuses a move from an address the configuration declares)."""
    found, out = defined_in_maps(repo), {}
    rel = lambda f: f.relative_to(repo.root).as_posix()
    for env, entries in repo.unmanaged().items():
        drop = {p.key for p in found.get(env, [])}
        path = env / MOVED_UNMANAGED
        old = path.read_text() if path.exists() else ""
        text = re.sub(rf'^moved {{\n  from = {re.escape(CATCH_ALL)}\.\w+\.\w+\["([^"/]+)(?:/[^"]*)?"\]\n  to   = [^\n]+\n}}\n\n?',
                      lambda m: "" if m[1] in entries and m[1] not in drop else m[0], old, flags=re.M)
        for b in root_moves(repo, env, found.get(env, [])):
            text = appended(text, b)
        if drop:
            out[rel(env / UNMANAGED)] = unmanaged_text({k: v for k, v in entries.items() if k not in drop})
        if text != old:
            out[rel(path)] = text.strip("\n") + "\n" if text.strip() else ""
    return out


def stale(repo: Repository) -> dict[str, str]:
    """The generated files whose text differs from what is on disk => their new text."""
    return {rel: text for rel, text in all_files(repo).items() if not (repo.root / rel).exists() or (repo.root / rel).read_text() != text}


def update(repo: Repository) -> list[str]:
    """Write the stale files; the ones written. The tools that add, move or delete an object file call it."""
    files = stale(repo)
    for rel, text in files.items():
        (repo.root / rel).write_text(text)
    return list(files)


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--check", action="store_true", help="do not write; exit 1 if any file is stale")


def run(args: argparse.Namespace, cfg: Config) -> None:
    repo = Repository(cfg)
    try:
        if args.check:
            for rel in (files := stale(repo)):
                print(f"stale: {rel} - run `mise run folders` and commit the result", file=sys.stderr)
            sys.exit(1 if files else 0)
        for rel in update(repo):
            print(f"wrote {rel}")
    except ValueError as e:
        sys.exit(str(e))


COMMAND = Command("folders", "Write each data folder's variables.tf, outputs.tf, terraform.tf and environments/prod/teams.tf (--check: fail if stale)", arguments, run, __doc__)
