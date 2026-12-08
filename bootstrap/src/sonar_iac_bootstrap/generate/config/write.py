"""The writer: a generation's result into the repository as HCL (hcl.py), the environment's main.tf and outputs.tf,
the folders' generated files, the platform data, the report and needs_rename.csv - never deleting a file. Without
force, a file that exists is kept (staged onboarding, SQ-83); the workspace's written.json lists what this run
wrote, for generate-imports."""

import csv
import json
import shutil
import sys
from pathlib import Path

from sonar_iac import folders
from sonar_iac.common import keep_history
from sonar_iac.config import Config
from sonar_iac.repository import GENERATED, Repository
from sonar_iac_bootstrap.generate.config.hcl import Layout, module_names, out_file, render
from sonar_iac_bootstrap.generate.config.model import Report
from sonar_iac_bootstrap.generate.config.run import Generated
from sonar_iac_bootstrap.workspace import Workspace


class Writer:
    def __init__(self, cfg: Config, ws: Workspace) -> None:
        self.cfg, self.ws, self.layout = cfg, ws, Layout.of(cfg)

    def write(self, result: Generated, report: Path, force: bool) -> None:
        cfg, out, model = self.cfg, self.cfg.root, result.model
        existing = [p for p in cfg.data.rglob("*.tf")]
        files = render(model, self.layout)
        mods = module_names(model)
        objects = {p: out_file(p, mods, self.layout) for p in model if not p.endswith("_team.yml")}
        if not force and (clash := sorted(f for p, f in objects.items() if p.startswith("data/projects/") and (out / f).exists())):
            sys.exit(f"{len(clash)} new project(s) would overwrite another project's file ({clash[0]}, ...): generate with --force")
        kept = {rel for rel in files if not force and (out / rel).exists()}
        for rel, text in files.items():
            if rel not in kept:
                (out / rel).parent.mkdir(parents=True, exist_ok=True)
                (out / rel).write_text(text)
        for kind in folders.KINDS:
            (cfg.data / kind).mkdir(parents=True, exist_ok=True)  # main.tf calls them, objects or not
        generated = folders.all_files(Repository(cfg))  # from the files just written, as `mise run folders` does
        for rel, text in generated.items():
            (out / rel).write_text(text)
        for f in sorted({p.relative_to(out).as_posix() for p in existing} - set(files) - set(generated)) if force else []:  # else: on disk = onboarded
            result.report.note("Stale files (not written by this run - delete or keep by hand)", f)
        self.ws.model.parent.mkdir(parents=True, exist_ok=True)
        self.ws.model.write_text(json.dumps(model, indent=1) + "\n")  # what generate-imports computes the addresses from
        # All of it into the base: every environment starts from this instance's data and overrides its own.
        base, tfvars = cfg.base_file, result.tfvars
        # onboarded = an object file in data/ (the starter base.tfvars.json is example data). Wrong only after a platform-only run
        # on an instance with no gate or profile: the platform imports come again, which OpenTofu skips for what is in the state
        platform = force or not [f for f in existing if f.name not in GENERATED]
        if not platform:  # onboarded: only the permission sets the new projects use are added
            tfvars = (old := json.loads(base.read_text())) | {"permission_sets": dict(sorted((tfvars["permission_sets"] | old.get("permission_sets", {})).items()))}
        if base.exists() and not self.ws.starter_base.exists():  # once: `reset` restores it
            self.ws.starter_base.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(base, self.ws.starter_base)
        base.parent.mkdir(parents=True, exist_ok=True)
        base.write_text(json.dumps(tfvars, indent=2) + "\n")
        self.ws.written.write_text(json.dumps({"platform": platform, "paths": sorted(p for p, f in objects.items() if f not in kept)}, indent=1) + "\n")
        lines = ["# Generation report", "", "From sonar-iac-bootstrap generate-config. Nothing listed here is changed by OpenTofu.", ""]
        for section, items in sorted(result.report.sections.items()):
            lines += [f"## {section} ({len(items)})", "", *[f"- {i}" for i in items], ""]
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text("\n".join(lines))
        write_needs_rename(result.report, report.parent / "needs_rename.csv")
        keep_history(report)
        keep_history(report.parent / "needs_rename.csv")


def write_needs_rename(report: Report, path: Path) -> None:
    """Gates / profiles whose name contains '/': their project associations were left out.
    Rename them in SonarQube (UI, or api/qualitygates/rename, api/qualityprofiles/rename), then
    fetch + generate again - the associations come back."""
    with path.open("w", newline="", encoding="utf-8-sig") as f:  # BOM: Excel opens UTF-8 correctly
        w = csv.writer(f)
        w.writerow(["kind", "name", "language", "suggested_name", "projects", "project_keys"])
        for (kind, name, lang), keys in sorted(report.needs_rename.items()):
            w.writerow([kind, name, lang, name.replace("/", "-"), len(keys), " ".join(sorted(keys))])
