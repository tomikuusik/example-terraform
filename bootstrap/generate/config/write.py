"""Write the converted files, the report and needs_rename.csv - never deleting a file."""

import csv
import json
import sys
from pathlib import Path
from typing import Any

from bootstrap.generate.config.context import DATA_DIRS, HEADER, Converter
from bootstrap.lib.hcl import dump_default
from tools.lib.common import Json, dump_yaml, keep_history
from tools.lib.platform import PLATFORM_FILE

REPO = Path(__file__).resolve().parents[3]  # the committed modules/platform/variables.tf is the template


def write(conv: Converter, tfvars: Json, out: Path, env_dir: Path, report: Path, force: bool) -> None:
    # The platform data (modules/platform/variables.tf) is always overwritten; real data files only with --force.
    existing = [*(out / "projects").rglob("*.y*ml"), *(out / "config").glob("*/**/*.yaml")]
    if existing and not force:
        sys.exit(f"{out} already has data files ({existing[0]}, ...) - use --force to overwrite file by file")
    # The full layout, so people (and generate/schemas.py) can add files to empty folders too.
    for d in DATA_DIRS:
        (out / d).mkdir(parents=True, exist_ok=True)
        if not any((out / d).iterdir()):
            (out / d / ".gitkeep").touch()
    # Never deleted (a hand-made file looks the same): reported, so a removed gate is not recreated by the next apply.
    for f in sorted({p.relative_to(out).as_posix() for p in existing} - set(conv.files)):
        conv.note("Stale files (not written by this run - delete or keep by hand)", f)
    write_platform(out, {k.split("#")[1]: d for k, (d, _) in conv.files.items() if "#" in k})
    for rel, (data, schema) in conv.files.items():
        if "#" in rel:
            continue
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(dump_yaml(data, schema, HEADER))
    (out / env_dir).mkdir(parents=True, exist_ok=True)
    (out / env_dir / "terraform.auto.tfvars.json").write_text(json.dumps(tfvars, indent=2) + "\n")
    lines = ["# Generation report", "", "From bootstrap/generate/config/. Nothing listed here is changed by OpenTofu.", ""]
    for section, items in sorted(conv.report.items()):
        lines += [f"## {section} ({len(items)})", "", *[f"- {i}" for i in items], ""]
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(lines))
    write_needs_rename(conv, report.parent / "needs_rename.csv")
    keep_history(report)
    keep_history(report.parent / "needs_rename.csv")


def write_platform(out: Path, data: dict[str, Any]) -> None:
    """PLATFORM_FILE under out, overwritten: the committed file with each data variable's default set."""
    text = (REPO / PLATFORM_FILE).read_text()
    for name, value in data.items():
        text = dump_default(text, name, value)
    path = out / PLATFORM_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def write_needs_rename(conv: Converter, path: Path) -> None:
    """Gates / profiles whose name contains '/': their project associations were left out.
    Rename them in SonarQube (UI, or api/qualitygates/rename, api/qualityprofiles/rename), then
    fetch + generate again - the associations come back."""
    with path.open("w", newline="", encoding="utf-8-sig") as f:  # BOM: Excel opens UTF-8 correctly
        w = csv.writer(f)
        w.writerow(["kind", "name", "language", "suggested_name", "projects", "project_keys"])
        for (kind, name, lang), keys in sorted(conv.needs_rename.items()):
            w.writerow([kind, name, lang, name.replace("/", "-"), len(keys), " ".join(sorted(keys))])
