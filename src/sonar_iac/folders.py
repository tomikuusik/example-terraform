"""Write the generated files of every data folder from its object files (SQ-77): variables.tf, outputs.tf,
terraform.tf, and each sharing environment's teams.tf (one module per data/projects folder and per folder of its
own projects/). Run it after adding, renaming
or deleting an object file or a team folder; the bootstrap writes the same files.

  uv run sonar-iac folders           # (re)write the files
  uv run sonar-iac folders --check   # exit 1 if any is stale (bin/check)

Folders: data/quality_gates, data/quality_profiles, data/applications, data/portfolios, data/projects/<team>,
environments/<env>/projects/<team>. teams.tf is kept in the main environment and in every environment that has one
(`test`: the same data, another instance); an environment without one calls the folders it manages in its main.tf.
A team in both data/projects and an environment's own projects/ fails, and so does a key that a root defines and
holds in its catch-all map (unmanaged.auto.tfvars.json).
"""

import argparse
import json
import os
import sys
from pathlib import Path

from sonar_iac.command import Command
from sonar_iac.config import Config
from sonar_iac.hcl import Json, Ref, block, ident, literal, modules
from sonar_iac.platform import UNMANAGED
from sonar_iac.projects import Project
from sonar_iac.repository import Repository

PROVIDER = '''terraform {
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
KINDS = ("quality_gates", "quality_profiles", "applications", "portfolios")


def variables(*names: str) -> str:
    return "\n".join(block("variable", [n], [("description", DESCRIPTIONS[n]), ("type", Ref("any"))]) for n in names)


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


def teams(sources: dict[str, str]) -> str:
    """A sharing root's teams.tf: one module per team folder it runs (team => source from the root module), and their
    projects merged."""
    names = sorted(sources)
    blocks = [block("module", [f"team_{ident(t)}"], [
        ("source", sources[t]), ("depends_on", Ref("[module.platform]")),
        ("gates", Ref("module.gates.all")), ("profiles", Ref("module.profiles.all")), ("conventions", Ref("module.platform.conventions"))]) for t in names]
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
    for d in [*(cfg.data / k for k in KINDS), *(t.path for t in repo.team_folders())]:
        if d.is_dir():
            out |= folder_files(d.relative_to(cfg.root).as_posix(), modules(d))
    check_unmanaged(repo)
    for env in repo.sharing():
        out[(env / TEAMS).relative_to(cfg.root).as_posix()] = teams(team_sources(repo, env))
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


def check_unmanaged(repo: Repository) -> None:
    """ValueError naming the files when a key a root defines (a team folder it runs) is also in its catch-all map."""
    errors = [f"project key {p.key!r} is in {p.path.relative_to(repo.root).as_posix()} and in "
              f"{(env / UNMANAGED).relative_to(repo.root).as_posix()} - drop it from the map (`sonar-iac promote` does)"
              for env, found in defined_in_maps(repo).items() for p in found]
    if errors:
        raise ValueError("; ".join(errors))


def write_unmanaged(env: Path, entries: dict[str, Json]) -> None:
    """Write an environment's catch-all map, keys sorted."""
    (env / UNMANAGED).write_text(json.dumps({"unmanaged": entries}, indent=2, sort_keys=True, ensure_ascii=False) + "\n")


def drop_defined(repo: Repository) -> list[Path]:
    """Remove from each catch-all map the keys a team folder its root runs defines; the maps changed."""
    maps = repo.unmanaged()
    changed = []
    for env, found in defined_in_maps(repo).items():
        keys = {p.key for p in found}
        write_unmanaged(env, {k: v for k, v in maps[env].items() if k not in keys})
        changed.append(env / UNMANAGED)
    return changed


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
