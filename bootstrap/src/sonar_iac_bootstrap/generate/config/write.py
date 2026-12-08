"""Write the data as HCL (config/hcl.py), the environment's main.tf and outputs.tf, the report and needs_rename.csv -
never deleting a file. Without force, a file that exists is kept (staged onboarding, SQ-83); WRITTEN lists what this
run wrote, for imports.py."""

import csv
import json
import sys
from pathlib import Path

from sonar_iac import folders
from sonar_iac.common import Json, keep_history
from sonar_iac.platform import BASE_FILE
from sonar_iac_bootstrap.generate.config.context import Converter
from sonar_iac_bootstrap.generate.config.hcl import module_names, out_file, render

MODEL = Path(".bootstrap/derived/model.json")
WRITTEN = Path(".bootstrap/derived/written.json")  # {"platform": bool, "paths": [model paths]}: what imports.py covers


def write(conv: Converter, tfvars: Json, out: Path, env_dir: Path, report: Path, force: bool) -> None:
    existing = [p for p in (out / "data").rglob("*.tf")]
    model = {k: v[0] for k, v in conv.files.items()}
    files = render(model, env_dir.as_posix())
    mods = module_names(model)
    objects = {p: out_file(p, mods) for p in model if not p.endswith("_team.yml")}
    if not force and (clash := sorted(f for p, f in objects.items() if p.startswith("data/projects/") and (out / f).exists())):
        sys.exit(f"{len(clash)} new project(s) would overwrite another project's file ({clash[0]}, ...): generate with --force")
    kept = {rel for rel in files if not force and (out / rel).exists()}
    for rel, text in files.items():
        if rel not in kept:
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            (out / rel).write_text(text)
    for kind in ("quality_gates", "quality_profiles", "applications", "portfolios"):
        (out / "data" / kind).mkdir(parents=True, exist_ok=True)  # main.tf calls them, objects or not
    generated = folders.all_files(out)  # from the files just written, as `mise run folders` does
    for rel, text in generated.items():
        (out / rel).write_text(text)
    for f in sorted({p.relative_to(out).as_posix() for p in existing} - set(files) - set(generated)) if force else []:  # else: on disk = onboarded
        conv.note("Stale files (not written by this run - delete or keep by hand)", f)
    (out / MODEL).parent.mkdir(parents=True, exist_ok=True)
    (out / MODEL).write_text(json.dumps(model, indent=1) + "\n")  # what imports.py computes the addresses from
    # All of it into the base: every environment starts from this instance's data and overrides its own.
    base = out / env_dir.parent / BASE_FILE
    # onboarded = an object file in data/ (the starter base.tfvars.json is example data). Wrong only after a platform-only run
    # on an instance with no gate or profile: the platform imports come again, which OpenTofu skips for what is in the state
    platform = force or not [f for f in existing if f.name not in ("variables.tf", "outputs.tf", "terraform.tf")]
    if not platform:  # onboarded: only the permission sets the new projects use are added
        tfvars = (old := json.loads(base.read_text())) | {"permission_sets": dict(sorted((tfvars["permission_sets"] | old.get("permission_sets", {})).items()))}
    base.parent.mkdir(parents=True, exist_ok=True)
    base.write_text(json.dumps(tfvars, indent=2) + "\n")
    (out / WRITTEN).write_text(json.dumps({"platform": platform, "paths": sorted(p for p, f in objects.items() if f not in kept)}, indent=1) + "\n")
    lines = ["# Generation report", "", "From sonar-iac-bootstrap generate-config. Nothing listed here is changed by OpenTofu.", ""]
    for section, items in sorted(conv.report.items()):
        lines += [f"## {section} ({len(items)})", "", *[f"- {i}" for i in items], ""]
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(lines))
    write_needs_rename(conv, report.parent / "needs_rename.csv")
    keep_history(report)
    keep_history(report.parent / "needs_rename.csv")


def write_needs_rename(conv: Converter, path: Path) -> None:
    """Gates / profiles whose name contains '/': their project associations were left out.
    Rename them in SonarQube (UI, or api/qualitygates/rename, api/qualityprofiles/rename), then
    fetch + generate again - the associations come back."""
    with path.open("w", newline="", encoding="utf-8-sig") as f:  # BOM: Excel opens UTF-8 correctly
        w = csv.writer(f)
        w.writerow(["kind", "name", "language", "suggested_name", "projects", "project_keys"])
        for (kind, name, lang), keys in sorted(conv.needs_rename.items()):
            w.writerow([kind, name, lang, name.replace("/", "-"), len(keys), " ".join(sorted(keys))])
