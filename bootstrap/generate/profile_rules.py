"""Write the rules of every existing profile file from the raw data (SQ-68): for a setup bootstrapped before
profile rules were managed, whose data files must not be generated again. Only the top-level `rules:` block of
each data/quality_profiles/<language>/<slug>.yaml changes; the rest of the file, comments included, stays.

  uv run python -m bootstrap.fetch.sonarqube --profiles-only   # GET only: quality_profiles.json with active rules
  uv run python -m bootstrap.generate.profile_rules

Offline: reads .bootstrap/raw/sonarqube/quality_profiles.json and the profile files, writes the profile files.
"""

import argparse
import json
import sys
from pathlib import Path

import yaml

from bootstrap.generate.config.platform import profile_rules
from tools.lib.common import Json, load_yaml

CONFIG: Json = {
    "data": ".",
    "snapshot": ".bootstrap/raw/sonarqube",
}


def with_rules(text: str, rules: Json) -> str:
    """text with its top-level `rules:` block (the line and the indented or blank lines below it) replaced by
    rules, appended at the end; no block when rules is empty."""
    lines = text.splitlines(keepends=True)
    start = next((i for i, line in enumerate(lines) if line.startswith("rules:")), None)
    if start is not None:
        end = start + 1
        while end < len(lines) and (lines[end][:1] in (" ", "\t") or not lines[end].strip()):
            end += 1
        lines[start:end] = []
    out = "".join(lines)
    if out and not out.endswith("\n"):
        out += "\n"
    return out + (yaml.safe_dump({"rules": rules}, sort_keys=False, allow_unicode=True) if rules else "")


def update(data: Path, snapshot: list[Json]) -> tuple[list[Path], list[str]]:
    """Writes each profile file whose rules differ. Returns (the files written, problems)."""
    by_key = {p["key"]: p for p in snapshot}
    by_name = {(p["language"], p["name"]): p for p in snapshot if not p["isBuiltIn"]}
    written, problems = [], []
    for f in sorted((data / "data/quality_profiles").glob("*/*.yaml")):
        d = load_yaml(f)
        p = by_name.get((d.get("language"), d.get("name")))
        if p is None:
            problems.append(f"{f}: no managed profile '{d.get('name')}' ({d.get('language')}) in the raw data - left as is")
            continue
        rules = profile_rules(p, by_key)
        if rules is None:
            problems.append(f"{f}: the raw data has no active rules for '{p['name']}' - left as is")
            continue
        text = f.read_text()
        if (new := with_rules(text, rules)) != text:
            f.write_text(new)
            written.append(f)
    return written, problems


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", default=CONFIG["data"], help="repository root with data/ (default: %(default)s)")
    p.add_argument("--snapshot", default=CONFIG["snapshot"], help="raw SonarQube data (default: %(default)s)")
    args = p.parse_args()
    snapshot = json.loads((Path(args.snapshot) / "quality_profiles.json").read_text())
    if not any("active_rules" in x for x in snapshot):
        sys.exit("the raw data has no active rules (fetched before SQ-68): run `uv run python -m bootstrap.fetch.sonarqube --profiles-only` first")
    written, problems = update(Path(args.data), snapshot)
    for f in written:
        print(f"wrote {f}")
    for x in problems:
        print(f"WARNING: {x}", file=sys.stderr)
    print(f"{len(written)} profile file(s) changed. Next: mise run check, then plan - expect only creates of "
          "sonarqube_qualityprofile_activate_rule / _deactivate_rule, 0 to destroy.")


if __name__ == "__main__":
    main()
