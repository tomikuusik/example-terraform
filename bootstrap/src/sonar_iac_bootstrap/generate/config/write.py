"""The writer: a generation's result into the repository as HCL (hcl.py), the environment's main.tf and outputs.tf,
the folders' generated files, the platform data, the report and needs_rename.csv - never deleting a file. Without
force, a file that exists is kept (staged onboarding, SQ-83); the workspace's written.json lists what this run
wrote, for generate-imports. Without force, written.json and model.json add to the previous ones (SQ-129): the
imports of an earlier run stay (a kept file keeps its recorded entry); reset or force starts over. With --into
(write_into) the workspace is the environment's, and only its own team and view folders are written. A source other than the
main environment (SQ-167) runs write, then write_into, with one Writer."""

import csv
import dataclasses
import json
import shutil
import sys
from pathlib import Path

from sonar_iac import folders
from sonar_iac.common import Json, keep_history
from sonar_iac.config import Config
from sonar_iac.platform import ENV_FILE
from sonar_iac.repository import GENERATED, Repository
from sonar_iac_bootstrap.generate.config.hcl import Layout, module_names, out_file, render, teams, views
from sonar_iac_bootstrap.generate.config.model import Report
from sonar_iac_bootstrap.generate.config.run import Generated
from sonar_iac_bootstrap.generate.config.shared import Shared
from sonar_iac_bootstrap.lib.snapshot import Snapshot
from sonar_iac_bootstrap.workspace import Workspace

HOST_SETTINGS = ("sonar.core.serverBaseURL", "sonar.lf.logoUrl")


def split_host(tfvars: Json) -> tuple[Json, Json]:
    """(the rest, the instance's host and URL settings): the host and URLs belong to one root, and are never copied to another."""
    settings = tfvars.get("settings", {})
    mine = {k: tfvars[k] for k in ("sonar_host",) if k in tfvars}
    if own := {k: v for k, v in settings.items() if k in HOST_SETTINGS}:
        mine["settings"] = own
    rest = {k: v for k, v in tfvars.items() if k != "sonar_host"}
    if "settings" in rest:
        rest["settings"] = {k: v for k, v in settings.items() if k not in HOST_SETTINGS}
    return rest, mine


def over(old: Json, values: Json) -> Json:
    """values over old, the settings merged by key."""
    out = old | values
    if "settings" in old or "settings" in values:
        out["settings"] = old.get("settings", {}) | values.get("settings", {})
    return out


def own_values(snap: Snapshot) -> Json:
    """The instance's host and URL settings, from an environment's own fetch."""
    inst = snap["instance.json"]
    settings = {s["key"]: s["value"] for s in inst["settings"] if s["key"] in HOST_SETTINGS and "value" in s and not s.get("inherited")}
    return ({"sonar_host": inst["host"]} if inst.get("host") else {}) | ({"settings": settings} if settings else {})


def read_own(cfg: Config, env: str) -> Json:
    own = cfg.environment(env) / ENV_FILE
    return json.loads(own.read_text()) if own.exists() else {}


def write_own(cfg: Config, ws: Workspace, env: str, values: Json, whole: bool = False) -> None:
    """values into env's terraform.auto.tfvars.json, keeping its other keys and settings (whole: only its host and
    URLs where values has none); the file as it was first is kept in the workspace, for reset."""
    own = cfg.environment(env) / ENV_FILE
    old = read_own(cfg, env)
    if whole:
        old = split_host(old)[1]
    if own.exists() and not ws.starter_host.exists():
        ws.starter_host.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(own, ws.starter_host)
    own.parent.mkdir(parents=True, exist_ok=True)
    own.write_text(json.dumps(over(old, values), indent=2) + "\n")


class Writer:
    def __init__(self, cfg: Config, ws: Workspace) -> None:
        self.cfg, self.ws, self.layout = cfg, ws, Layout.of(cfg)
        self.fresh = True

    def write(self, result: Generated, report: Path, force: bool, env: str | None = None) -> None:
        """data/ and the platform data, into env's own file (the source; default: the main environment)."""
        cfg, out, model = self.cfg, self.cfg.root, result.model
        existing = [p for p in cfg.data.rglob("*.tf")]
        files = render(model, self.layout)
        mods = module_names(model)
        objects = {p: out_file(p, mods, self.layout) for p in model if not p.endswith("_team.yml")}
        kept = self.put(files, objects, force)
        for kind in folders.KINDS:
            (cfg.data / kind).mkdir(parents=True, exist_ok=True)
        generated = self.generated()
        for f in sorted({p.relative_to(out).as_posix() for p in existing} - set(files) - set(generated)) if force else []:
            result.report.note("Stale files (not written by this run - delete or keep by hand)", f)
        source = env or cfg.main_environment
        platform = force or not [f for f in existing if f.name not in GENERATED]
        if platform:
            write_own(cfg, self.ws, source, result.tfvars, whole=True)
        else:
            old = read_own(cfg, source).get("permission_sets", {})
            write_own(cfg, self.ws, source, {"permission_sets": dict(sorted((result.tfvars["permission_sets"] | old).items()))})
        self.record(model, objects, kept, force, platform)
        write_report(result.report, report)

    def write_into(self, result: Generated, report: Path, force: bool, env: str, shared: Shared) -> None:
        """The projects, into the environment's own team folders (environments/<env>/projects/<team>), referring to
        the gates and profiles of data/, and the views data/ cannot hold yet into its own applications/ and portfolios/
        (SQ-171); no platform data."""
        layout = dataclasses.replace(self.layout, data=self.cfg.environment(env).relative_to(self.cfg.root).as_posix())
        model = result.model
        mods = module_names(model)
        own = shared.own_views(model)
        objects = {p: out_file(p, mods, layout) for p in model if (p.startswith("data/projects/") and not p.endswith("_team.yml")) or p in own}
        files = teams(model, *shared.modules_of(model), layout) | views(model, {p: m for p, m in (mods["applications"] | mods["portfolios"]).items() if p in own}, layout)
        kept = self.put(files, objects, force)
        self.generated()
        self.record(model, objects, kept, force, False)
        write_report(result.report, report)

    def put(self, files: dict[str, str], objects: dict[str, str], force: bool) -> set[str]:
        """Write the rendered files; the ones kept because they exist (without force)."""
        out = self.cfg.root
        if not force and (clash := sorted(f for p, f in objects.items() if p.startswith("data/projects/") and (out / f).exists())):
            sys.exit(f"{len(clash)} new project(s) would overwrite another project's file ({clash[0]}, ...): generate with --force")
        kept = {rel for rel in files if not force and (out / rel).exists()}
        for rel, text in files.items():
            if rel not in kept:
                (out / rel).parent.mkdir(parents=True, exist_ok=True)
                (out / rel).write_text(text)
        return kept

    def generated(self) -> dict[str, str]:
        """Write the files sonar-iac folders generates, from the object files on disk."""
        generated = folders.all_files(Repository(self.cfg))
        for rel, text in generated.items():
            (self.cfg.root / rel).write_text(text)
        return generated

    def record(self, model: dict[str, Json], objects: dict[str, str], kept: set[str], force: bool, platform: bool) -> None:
        """model.json and written.json of the workspace: added to the previous ones, unless force (only the Writer's first
        record starts over: a source's run records data/ and its own folders in turn)."""
        force, self.fresh = force and self.fresh, False
        old_model = json.loads(self.ws.model.read_text()) if not force and self.ws.model.exists() else {}
        old_written: Json = json.loads(self.ws.written.read_text()) if not force and self.ws.written.exists() else {"platform": False, "paths": []}
        fresh = {p: d for p, d in model.items() if p not in old_model or (p in objects and objects[p] not in kept)}
        self.ws.model.parent.mkdir(parents=True, exist_ok=True)
        self.ws.model.write_text(json.dumps(old_model | fresh, indent=1) + "\n")
        self.ws.written.write_text(json.dumps({"platform": platform or old_written["platform"],
                                          "paths": sorted(set(old_written["paths"]) | {p for p, f in objects.items() if f not in kept})}, indent=1) + "\n")


def write_report(report: Report, path: Path) -> None:
    lines = ["# Generation report", "", "From sonar-iac-bootstrap generate-config. Nothing listed here is changed by OpenTofu.", ""]
    for section, items in sorted(report.sections.items()):
        lines += [f"## {section} ({len(items)})", "", *[f"- {i}" for i in items], ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines))
    write_needs_rename(report, path.parent / "needs_rename.csv")
    keep_history(path, path.parent / "needs_rename.csv")


def write_needs_rename(report: Report, path: Path) -> None:
    """Gates / profiles whose name contains '/': their project associations were left out.
    Rename them in SonarQube (UI, or api/qualitygates/rename, api/qualityprofiles/rename), then
    fetch + generate again - the associations come back."""
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["kind", "name", "language", "suggested_name", "projects", "project_keys"])
        for (kind, name, lang), keys in sorted(report.needs_rename.items()):
            w.writerow([kind, name, lang, name.replace("/", "-"), len(keys), " ".join(sorted(keys))])
