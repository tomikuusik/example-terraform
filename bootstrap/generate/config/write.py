"""Write the data as HCL (config/hcl.py), the environment's main.tf and outputs.tf, the report and needs_rename.csv -
never deleting a file."""

import csv
import json
import sys
from pathlib import Path

from bootstrap.generate.config.context import Converter
from bootstrap.generate.config.hcl import render
from tools import folders
from tools.lib.common import Json, keep_history
from tools.lib.platform import BASE_FILE

MODEL = Path(".bootstrap/derived/model.json")


def write(conv: Converter, tfvars: Json, out: Path, env_dir: Path, report: Path, force: bool) -> None:
    existing = [p for p in (out / "data").rglob("*.tf")]
    if existing and not force:
        sys.exit(f"{out} already has data files ({existing[0]}, ...) - use --force to overwrite file by file")
    model = {k: v[0] for k, v in conv.files.items()}
    files = render(model, env_dir.as_posix())
    for rel, text in files.items():
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    for kind in ("quality_gates", "quality_profiles", "applications", "portfolios"):
        (out / "data" / kind).mkdir(parents=True, exist_ok=True)  # main.tf calls them, objects or not
    generated = folders.all_files(out)  # from the files just written, as `mise run folders` does
    for rel, text in generated.items():
        (out / rel).write_text(text)
    for f in sorted({p.relative_to(out).as_posix() for p in existing} - set(files) - set(generated)):
        conv.note("Stale files (not written by this run - delete or keep by hand)", f)
    (out / MODEL).parent.mkdir(parents=True, exist_ok=True)
    (out / MODEL).write_text(json.dumps(model, indent=1) + "\n")  # what imports.py computes the addresses from
    # All of it into the base: every environment starts from this instance's data and overrides its own.
    (out / env_dir.parent).mkdir(parents=True, exist_ok=True)
    (out / env_dir.parent / BASE_FILE).write_text(json.dumps(tfvars, indent=2) + "\n")
    lines = ["# Generation report", "", "From bootstrap/generate/config/. Nothing listed here is changed by OpenTofu.", ""]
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
