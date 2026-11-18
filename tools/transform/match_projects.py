"""Match GitHub repositories to SonarQube projects by project key: the project whose key is
exactly "<org>:<repo_name>" gets that repository's sof_code / service_id. Offline.

  uv run python -m tools.transform.match_projects
  uv run python -m tools.transform.match_projects --self-test

Inputs: raw SonarQube projects (tools/fetch/sonarqube.py) and the parsed GitHub properties
(tools/transform/github_properties.py). Writes project key => {sof_code, service_id} and a
report of what did not match (incl. keys that differ only in upper/lower case - the match
is exact on purpose; fix the key or the repository name, then re-run).
"""

import argparse
import json
from pathlib import Path

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG = {
    "sonarqube": ".bootstrap/raw/sonarqube/projects.json",
    "github": ".bootstrap/derived/github_properties.json",
    "out": ".bootstrap/derived/project_properties.json",
    "report": ".bootstrap/reports/match.md",
}


def match(project_keys: list[str], repos: dict[str, dict]) -> tuple[dict[str, dict], dict[str, list[str]]]:
    """Returns (project key => properties, report sections)."""
    matched = {k: repos[k] for k in project_keys if k in repos}
    by_lower = {k.lower(): k for k in project_keys}
    case_only = sorted(f"{r} (GitHub) vs {by_lower[r.lower()]} (SonarQube)" for r in repos
                       if r not in matched and r.lower() in by_lower)
    return matched, {
        "Matched": sorted(matched),
        "Differ only in upper/lower case (not matched)": case_only,
        "GitHub repositories without a SonarQube project": sorted(r for r in repos if r not in matched and r.lower() not in by_lower),
        "SonarQube projects without a GitHub repository": sorted(k for k in project_keys if k not in matched),
    }


def self_test() -> None:
    props = {"acme:pay": {"sof_code": "S1"}, "acme:Search": {"service_id": "7"}, "acme:gone": {"sof_code": "S2"}}
    matched, report = match(["acme:pay", "acme:search", "legacy"], props)
    assert matched == {"acme:pay": {"sof_code": "S1"}}, matched
    assert report["Differ only in upper/lower case (not matched)"] == ["acme:Search (GitHub) vs acme:search (SonarQube)"]
    assert report["GitHub repositories without a SonarQube project"] == ["acme:gone"]
    assert report["SonarQube projects without a GitHub repository"] == ["acme:search", "legacy"]
    print("self-test ok")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("sonarqube", "github", "out", "report"):
        p.add_argument(f"--{name}", default=CONFIG[name], help="default: %(default)s")
    p.add_argument("--self-test", action="store_true", help="run built-in checks and exit")
    args = p.parse_args()
    if args.self_test:
        return self_test()

    keys = [x["key"] for x in json.loads(Path(args.sonarqube).read_text())]
    matched, report = match(keys, json.loads(Path(args.github).read_text()))
    for path, text in ((args.out, json.dumps(matched, indent=1, sort_keys=True) + "\n"),
                       (args.report, "\n".join(["# GitHub -> SonarQube match", "", "Exact key match: <org>:<repo_name>.", ""]
                                               + [line for title, items in report.items()
                                                  for line in (f"## {title} ({len(items)})", "", *[f"- {i}" for i in items], "")]))):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(text)
    print(", ".join(f"{len(v)} {k.lower()}" for k, v in report.items()))
    print(f"-> {args.out}, {args.report}")


if __name__ == "__main__":
    main()
