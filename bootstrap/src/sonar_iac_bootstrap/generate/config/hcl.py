"""The data as HCL (SQ-75): each data folder a module, each object one module block, values passed by reference.

  data/quality_gates/<slug>.tf             module "<slug>"
  data/quality_profiles/<lang>_<slug>.tf   module "<lang>_<slug>"; a managed parent is module.<x>.name
  data/projects/<team>/_team.tf            locals { team = … }: values the team's projects share
  data/projects/<team>/<KEY>.tf            module "<key>"
  data/applications/<key>.tf, data/portfolios/<key>.tf
  <env>/main.tf, <env>/outputs.tf          the platform, gates, profiles and views; the teams are in teams.tf

With --into <env> (SQ-159) only the team folders, under environments/<env>/projects/, referring to the gates and
profiles of data/ (teams with the Layout's data set to the environment's root).

Input: the model the generator builds (path => data, model.py); output: path from the repository root => text,
in the folders of the Layout (the configuration's data, modules and main environment). Each folder's
variables.tf, outputs.tf, terraform.tf and <env>/teams.tf: sonar-iac folders, from these files.
"""

import posixpath
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from sonar_iac.common import Json
from sonar_iac.config import Config
from sonar_iac.hcl import Ref, block, encode, ident, string
from sonar_iac.projects import FIELDS, RESERVED_FILES, compose, team_file
from sonar_iac_bootstrap.generate.config.projects import PROPERTY_TAG_PREFIXES


@dataclass(frozen=True)
class Layout:
    """Where the rendered files go, as paths from the repository root."""
    data: str = "data"
    modules: str = "modules"
    env_dir: str = "environments/prod"

    @classmethod
    def of(cls, cfg: Config) -> "Layout":
        return cls(cfg.data_dir.as_posix(), cfg.modules_dir.as_posix(), cfg.main.relative_to(cfg.root).as_posix())

    def source(self, folder: str, module: str) -> str:
        """The relative path from data/<folder> to modules/<module>."""
        return posixpath.relpath(f"{self.modules}/{module}", f"{self.data}/{folder}")


def names(model: dict[str, Json], prefix: str, name: Any) -> dict[str, str]:
    """Model path => module name, unique within the folder (_2, _3 … on a clash)."""
    out: dict[str, str] = {}
    for path, data in sorted(model.items()):
        if not path.startswith(prefix):
            continue
        base = ident(name(path, data))
        n, x = 1, base
        while x in out.values() or x in RESERVED_FILES:
            n += 1
            x = f"{base}_{n}"
        out[path] = x
    return out


def gates(model: dict[str, Json], mods: dict[str, str], layout: Layout) -> dict[str, str]:
    out = {}
    for path, d in model.items():
        if path in mods and path.startswith("data/quality_gates/"):
            out[f"{layout.data}/quality_gates/{mods[path]}.tf"] = block("module", [mods[path]], [
                ("source", layout.source("quality_gates", "gate")), ("name", d["name"]), ("is_default", d.get("is_default") or None),
                ("conditions", d.get("conditions") or None)])
    return out


def profiles(model: dict[str, Json], mods: dict[str, str], layout: Layout) -> dict[str, str]:
    paths = {p: m for p, m in mods.items() if p.startswith("data/quality_profiles/")}
    by_name = {(model[p]["language"], model[p]["name"]): m for p, m in paths.items()}
    out = {}
    for path, m in paths.items():
        d = model[path]
        parent = d.get("parent")
        rules = d.get("rules") or {}
        out[f"{layout.data}/quality_profiles/{m}.tf"] = block("module", [m], [
            ("source", layout.source("quality_profiles", "profile")), ("name", d["name"]), ("language", d["language"]),
            ("parent", Ref(f"module.{by_name[(d['language'], parent)]}.name") if (d["language"], parent) in by_name else parent),
            ("is_default", d.get("is_default") or None), ("editors", d.get("editors")),
            ("activate", rules.get("activate")), ("deactivate", rules.get("deactivate"))])
    return out


def refs(d: Json, gate_mods: dict[str, str], profile_mods: dict[tuple[str, str], str]) -> Json:
    """d with its gate and profile slugs as references to the gates' and profiles' modules."""
    out = dict(d)
    if d.get("quality_gate"):
        out["quality_gate"] = Ref(f"var.gates.{gate_mods[d['quality_gate']]}.name")
    if d.get("quality_profiles"):
        out["quality_profiles"] = {lang: Ref(f"var.profiles.{profile_mods[(lang, s)]}.name") for lang, s in d["quality_profiles"].items()}
    return out


def team(folder: str, members: dict[str, str], model: dict[str, Json], team_data: Json,
         gate_mods: dict[str, str], profile_mods: dict[tuple[str, str], str], layout: Layout) -> dict[str, str]:
    base = f"{layout.data}/projects/{folder}"
    shared = refs(team_data, gate_mods, profile_mods)
    out = {}
    if shared:
        out[f"{base}/_team.tf"] = team_file(shared)
    for path, m in members.items():
        d = refs(model[path], gate_mods, profile_mods)
        derived = [f"{prefix}{d[f]}" for f, prefix in PROPERTY_TAG_PREFIXES.items() if d.get(f)]
        d["tags"] = (d.get("tags") or []) + derived
        out[f"{base}/{PurePosixPath(path).stem}.tf"] = block("module", [m], [
            ("source", layout.source(f"projects/{folder}", "project")), ("key", d["key"]), ("name", d["name"]),
            ("conventions", Ref("var.conventions")),
            *[(f, encode(compose(f, d.get(f) or None, shared))) for f in FIELDS]])
    return out


def views(model: dict[str, Json], mods: dict[str, str], layout: Layout) -> dict[str, str]:
    out = {}
    apps = {p: m for p, m in mods.items() if p.startswith("data/applications/")}
    pfs = {p: m for p, m in mods.items() if p.startswith("data/portfolios/")}
    for path, m in apps.items():
        d = model[path]
        out[f"{layout.data}/applications/{m}.tf"] = block("module", [m], [
            ("source", layout.source("applications", "application")), ("key", PurePosixPath(path).stem), ("name", d["name"]),
            ("description", d.get("description") or None), ("visibility", d.get("visibility")), ("tags", d.get("tags") or None),
            ("projects", [Ref(f"var.projects[{string(k)}]") for k in d.get("projects", [])])])
    for path, m in pfs.items():
        d = model[path]
        out[f"{layout.data}/portfolios/{m}.tf"] = block("module", [m], [
            ("source", layout.source("portfolios", "portfolio")), ("key", PurePosixPath(path).stem), ("name", d["name"]),
            ("description", d.get("description", "")), ("visibility", d.get("visibility")), ("selection_mode", d.get("selection_mode")),
            ("regexp", d.get("regexp")), ("tags", d.get("tags")),
            ("projects", [Ref(f"var.projects[{string(k)}]") for k in d.get("projects", [])] or None),
            ("applications", [Ref(f"var.applications[{string(k)}]") for k in d.get("applications", [])] or None)])
    return out


PLATFORM = '''module "platform" {{
  source = "{source}"

  permission_sets      = var.permission_sets
  standard_groups      = var.standard_groups
  settings             = var.settings
  multi_settings       = var.multi_settings
  field_settings       = var.field_settings
  secured_setting_keys = var.secured_setting_keys
  new_code_period      = var.new_code_period
  alm                  = var.alm
  standard_tags        = var.standard_tags
  project_key_pattern  = var.project_key_pattern

  permission_template_name = var.permission_template_name
  secured_settings         = var.secured_settings
  alm_secrets              = var.alm_secrets
}}
'''

OUTPUTS = '''locals {
  prod_host = try(jsondecode(file("${path.root}/../prod/terraform.auto.tfvars.json")).sonar_host, null)
}

output "platform_data_checked" {
  description = "true once the host and the gates passed their checks (every root runs them)."
  value       = true

  precondition {
    condition     = basename(abspath(path.root)) == "prod" || var.sonar_host != local.prod_host
    error_message = "sonar_host ${var.sonar_host} is prod's: only environments/prod targets prod's instance"
  }
  precondition {
    condition     = length([for g in module.gates.all : g if g.is_default]) <= 1
    error_message = "more than one default gate (is_default = true): ${join(", ", [for m, g in module.gates.all : m if g.is_default])}; the instance has one"
  }
}

output "projects_resolved" {
  description = "Project key => what the conventions made of it (tags, permissions)."
  value       = local.resolved
}

output "unmanaged_checked" {
  description = "true once no project is both in the catch-all and in a team folder."
  value       = true

  precondition {
    condition     = length(setintersection(keys(var.unmanaged), keys(local.projects))) == 0
    error_message = "in unmanaged and in a team folder: ${join(", ", sort(setintersection(keys(var.unmanaged), keys(local.projects))))}; run `mise run folders`: it drops them from unmanaged.auto.tfvars.json and moves them"
  }
}
'''


def environment(layout: Layout) -> dict[str, str]:
    """The environment's main.tf and outputs.tf; its teams.tf (sonar-iac folders) gives local.projects, local.resolved,
    its unmanaged.tf local.view_projects (the projects and the catch-all's: what views may name)."""
    env_dir = layout.env_dir
    data = posixpath.relpath(layout.data, env_dir)
    platform = PLATFORM.format(source=posixpath.relpath(f"{layout.modules}/platform", env_dir))
    mods = [block("module", ["gates"], [("source", f"{data}/quality_gates")]),
            block("module", ["profiles"], [("source", f"{data}/quality_profiles")]),
            block("module", ["applications"], [("source", f"{data}/applications"), ("projects", Ref("local.view_projects"))]),
            block("module", ["portfolios"], [("source", f"{data}/portfolios"), ("projects", Ref("local.view_projects")),
                                             ("applications", Ref("module.applications.all"))])]
    return {f"{env_dir}/main.tf": platform + "\n" + "\n".join(mods),
            f"{env_dir}/outputs.tf": OUTPUTS}


def module_names(model: dict[str, Json]) -> dict[str, dict[str, str]]:
    """Model path => module name, per folder: "quality_gates", "quality_profiles", "applications", "portfolios",
    "projects/<team>" (its projects). The one naming render and imports.py share."""
    stem = lambda p, d: PurePosixPath(p).stem
    out = {
        "quality_gates": names(model, "data/quality_gates/", stem),
        "quality_profiles": names(model, "data/quality_profiles/", lambda p, d: f"{d['language']}_{PurePosixPath(p).stem}"),
        "applications": names(model, "data/applications/", stem),
        "portfolios": names(model, "data/portfolios/", stem),
    }
    for f in sorted({PurePosixPath(p).parent.name for p in model if p.startswith("data/projects/")}):
        prefix = f"data/projects/{f}/"
        out[f"projects/{f}"] = names({p: d for p, d in model.items() if p.startswith(prefix) and not p.endswith("_team.yml")}, prefix,
                                     lambda p, d: d.get("module") or d["key"])
    return out


def out_file(path: str, mods: dict[str, dict[str, str]], layout: Layout = Layout()) -> str:
    """The .tf file render writes a model path to."""
    kind, rest = path.split("/", 2)[1:]
    if kind == "projects":
        return f"{layout.data}/projects/{PurePosixPath(rest).parent}/{PurePosixPath(rest).stem}.tf"
    return f"{layout.data}/{kind}/{mods[kind][path]}.tf"


def render(model: dict[str, Json], layout: Layout = Layout()) -> dict[str, str]:
    """Every file of the HCL layout from the model."""
    mods = module_names(model)
    gate_mods, profile_mods = mods["quality_gates"], mods["quality_profiles"]
    out = gates(model, gate_mods, layout) | profiles(model, profile_mods, layout) | views(model, mods["applications"] | mods["portfolios"], layout)
    by_slug = {PurePosixPath(p).stem: m for p, m in gate_mods.items()}
    by_lang_slug = {(model[p]["language"], PurePosixPath(p).stem): m for p, m in profile_mods.items()}
    return out | teams(model, by_slug, by_lang_slug, layout) | environment(layout)


def teams(model: dict[str, Json], gate_mods: dict[str, str], profile_mods: dict[tuple[str, str], str], layout: Layout) -> dict[str, str]:
    """Every team folder's files of the model; gate_mods and profile_mods: the module each gate and profile slug refers to."""
    mods, out = module_names(model), dict[str, str]()
    for f in [k.split("/", 1)[1] for k in mods if k.startswith("projects/")]:
        out |= team(f, mods[f"projects/{f}"], model, model.get(f"data/projects/{f}/_team.yml") or {}, gate_mods, profile_mods, layout)
    return out
