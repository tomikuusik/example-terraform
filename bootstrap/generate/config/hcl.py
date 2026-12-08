"""The data as HCL (SQ-75): each data folder a module, each object one module block, values passed by reference.

  data/quality_gates/<slug>.tf             module "<slug>"
  data/quality_profiles/<lang>_<slug>.tf   module "<lang>_<slug>"; a managed parent is module.<x>.name
  data/projects/<team>/_team.tf            locals { team = … }: values the team's projects share
  data/projects/<team>/<KEY>.tf            module "<key>"
  data/applications/<key>.tf, data/portfolios/<key>.tf
  <env>/main.tf, <env>/outputs.tf          the platform, gates, profiles and views; the teams are in teams.tf

Input: the model the converter builds (path => data, the YAML-era layout); output: path => text. Each folder's
variables.tf, outputs.tf, terraform.tf and <env>/teams.tf: tools/folders.py, from these files.
"""

from pathlib import PurePosixPath
from typing import Any

from bootstrap.generate.config.context import PROPERTY_TAG_PREFIXES
from tools.lib.common import Json
from tools.lib.hcl import Ref, block, ident, string, value

MODULES = "modules"


def source(folder: str, module: str) -> str:
    """The relative path from data/<folder> to modules/<module>."""
    return "../" * (folder.count("/") + 2) + f"{MODULES}/{module}"


def names(model: dict[str, Json], prefix: str, name: Any) -> dict[str, str]:
    """Model path => module name, unique within the folder (_2, _3 … on a clash)."""
    out: dict[str, str] = {}
    for path, data in sorted(model.items()):
        if not path.startswith(prefix):
            continue
        base = ident(name(path, data))
        n, x = 1, base
        while x in out.values():
            n += 1
            x = f"{base}_{n}"
        out[path] = x
    return out


def gates(model: dict[str, Json], mods: dict[str, str]) -> dict[str, str]:
    out = {}
    for path, d in model.items():
        if path in mods and path.startswith("data/quality_gates/"):
            out[f"data/quality_gates/{mods[path]}.tf"] = block("module", [mods[path]], [
                ("source", source("quality_gates", "gate")), ("name", d["name"]), ("is_default", d.get("is_default") or None),
                ("conditions", d.get("conditions") or None)])
    return out


def profiles(model: dict[str, Json], mods: dict[str, str]) -> dict[str, str]:
    paths = {p: m for p, m in mods.items() if p.startswith("data/quality_profiles/")}
    by_name = {(model[p]["language"], model[p]["name"]): m for p, m in paths.items()}
    out = {}
    for path, m in paths.items():
        d = model[path]
        parent = d.get("parent")
        rules = d.get("rules") or {}
        out[f"data/quality_profiles/{m}.tf"] = block("module", [m], [
            ("source", source("quality_profiles", "profile")), ("name", d["name"]), ("language", d["language"]),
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


FIELDS = ["visibility", "quality_gate", "quality_profiles", "tags", "group_roles", "user_roles", "exclude_standard_groups",
          "settings", "multi_settings", "field_settings", "links", "main_branch", "new_code_period", "binding"]


def composed(field: str, own: Any, team: Json) -> Any:
    """The project's value: its own, the team's (local.team.<field>), or both merged."""
    if field not in team:
        return own
    shared = Ref(f"local.team.{field}")
    if own in (None, {}, []):
        return shared
    if isinstance(own, dict):
        return Ref(f"merge({shared}, {inline(own)})")
    if isinstance(own, list):
        return Ref(f"concat({shared}, {inline(own)})")
    return own


def inline(v: Any) -> str:
    """A one-line map or list (inside merge / concat)."""
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{string(k)} = {inline(x)}" for k, x in v.items()) + " }"
    if isinstance(v, list):
        return "[" + ", ".join(inline(x) for x in v) + "]"
    return v if isinstance(v, Ref) else string(v) if isinstance(v, str) else str(v).lower() if isinstance(v, bool) else str(v)


def team(folder: str, members: dict[str, str], model: dict[str, Json], team_data: Json,
         gate_mods: dict[str, str], profile_mods: dict[tuple[str, str], str]) -> dict[str, str]:
    base = f"data/projects/{folder}"
    shared = refs(team_data, gate_mods, profile_mods)
    out = {}
    if shared:
        out[f"{base}/_team.tf"] = "# Values every project of the team shares; each project file names the ones it uses.\n" + \
            "locals {\n  team = " + value(shared, 1) + "\n}\n"
    for path, m in members.items():
        d = refs(model[path], gate_mods, profile_mods)
        derived = [f"{prefix}{d[f]}" for f, prefix in PROPERTY_TAG_PREFIXES.items() if d.get(f)]
        d["tags"] = (d.get("tags") or []) + derived
        out[f"{base}/{PurePosixPath(path).stem}.tf"] = block("module", [m], [
            ("source", source(f"projects/{folder}", "project")), ("key", d["key"]), ("name", d["name"]),
            ("conventions", Ref("var.conventions")),
            *[(f, composed(f, d.get(f) or None, shared)) for f in FIELDS]])
    return out


def views(model: dict[str, Json], mods: dict[str, str]) -> dict[str, str]:
    out = {}
    apps = {p: m for p, m in mods.items() if p.startswith("data/applications/")}
    pfs = {p: m for p, m in mods.items() if p.startswith("data/portfolios/")}
    for path, m in apps.items():
        d = model[path]
        out[f"data/applications/{m}.tf"] = block("module", [m], [
            ("source", source("applications", "application")), ("key", PurePosixPath(path).stem), ("name", d["name"]),
            ("description", d.get("description") or None), ("visibility", d.get("visibility")), ("tags", d.get("tags") or None),
            ("projects", [Ref(f"var.projects[{string(k)}]") for k in d.get("projects", [])])])
    for path, m in pfs.items():
        d = model[path]
        out[f"data/portfolios/{m}.tf"] = block("module", [m], [
            ("source", source("portfolios", "portfolio")), ("key", PurePosixPath(path).stem), ("name", d["name"]),
            ("description", d.get("description", "")), ("visibility", d.get("visibility")), ("selection_mode", d.get("selection_mode")),
            ("regexp", d.get("regexp")), ("tags", d.get("tags")),
            ("projects", [Ref(f"var.projects[{string(k)}]") for k in d.get("projects", [])] or None),
            ("applications", [Ref(f"var.applications[{string(k)}]") for k in d.get("applications", [])] or None)])
    return out


PLATFORM = '''module "platform" {
  source = "../../modules/platform"

  permission_sets      = local.permission_sets
  standard_groups      = local.standard_groups
  settings             = local.settings
  multi_settings       = local.multi_settings
  field_settings       = local.field_settings
  secured_setting_keys = local.secured_setting_keys
  new_code_period      = local.new_code_period
  alm                  = local.alm
  standard_tags        = local.standard_tags
  project_key_pattern  = local.project_key_pattern

  permission_template_name = local.permission_template_name
  secured_settings         = var.secured_settings
  alm_secrets              = var.alm_secrets
}
'''


def environment(env_dir: str) -> dict[str, str]:
    """The environment's main.tf and outputs.tf; its teams.tf (tools/folders.py) gives local.projects, local.resolved."""
    data = "../" * (env_dir.count("/") + 1) + "data"
    mods = [block("module", ["gates"], [("source", f"{data}/quality_gates")]),
            block("module", ["profiles"], [("source", f"{data}/quality_profiles")]),
            block("module", ["applications"], [("source", f"{data}/applications"), ("projects", Ref("local.projects"))]),
            block("module", ["portfolios"], [("source", f"{data}/portfolios"), ("projects", Ref("local.projects")),
                                             ("applications", Ref("module.applications.all"))])]
    return {f"{env_dir}/main.tf": "# Written by the bootstrap (generate/config); the teams: teams.tf (mise run folders).\n" + PLATFORM + "\n" + "\n".join(mods),
            f"{env_dir}/outputs.tf": block("output", ["projects_resolved"], [
                ("description", "Project key => what the conventions made of it (tags, permissions)."), ("value", Ref("local.resolved"))])}


def module_names(model: dict[str, Json]) -> dict[str, dict[str, str]]:
    """Model path => module name, per folder: "quality_gates", "quality_profiles", "applications", "portfolios",
    "projects/<team>" (its projects). The one naming render and imports.py share."""
    stem = lambda p, d: PurePosixPath(p).stem  # noqa: E731
    out = {
        "quality_gates": names(model, "data/quality_gates/", stem),
        "quality_profiles": names(model, "data/quality_profiles/", lambda p, d: f"{d['language']}_{PurePosixPath(p).stem}"),
        "applications": names(model, "data/applications/", stem),
        "portfolios": names(model, "data/portfolios/", stem),
    }
    for f in sorted({PurePosixPath(p).parent.name for p in model if p.startswith("data/projects/")}):
        prefix = f"data/projects/{f}/"
        out[f"projects/{f}"] = names({p: d for p, d in model.items() if p.startswith(prefix) and not p.endswith("_team.yml")}, prefix, lambda p, d: d["key"])
    return out


def render(model: dict[str, Json], env_dir: str) -> dict[str, str]:
    """Every file of the HCL layout from the model."""
    mods = module_names(model)
    gate_mods, profile_mods = mods["quality_gates"], mods["quality_profiles"]
    out = gates(model, gate_mods) | profiles(model, profile_mods) | views(model, mods["applications"] | mods["portfolios"])
    by_slug = {PurePosixPath(p).stem: m for p, m in gate_mods.items()}
    by_lang_slug = {(model[p]["language"], PurePosixPath(p).stem): m for p, m in profile_mods.items()}
    folders = [k.split("/", 1)[1] for k in mods if k.startswith("projects/")]
    for f in folders:
        out |= team(f, mods[f"projects/{f}"], model, model.get(f"data/projects/{f}/_team.yml") or {}, by_slug, by_lang_slug)
    return out | environment(env_dir)
