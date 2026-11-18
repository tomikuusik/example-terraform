"""Match GitHub repositories to SonarQube projects by project key, so a project gets its
repository's sof_code / service_id. Offline.

  uv run python -m tools.transform.match_projects
  uv run python -m tools.transform.match_projects --self-test

Keys follow several conventions (FOO:<repo>, FOO_<repo>, <org>:<repo>, ...), so the match is
driven by key patterns from bootstrap.yaml (github.match.key_patterns): regexes on the
SonarQube key, tried in order. The named group `repo` is compared with the repository name
(ignoring upper/lower case unless github.match.ignore_case is false); an optional group `org`
must also equal the repository's org. The first pattern that finds a repository decides.

Conflicts are kept, not dropped - every project is still generated, into projects/_conflict/
(tools/generate/config.py), and reports/match.md says what clashes:
  * one project, several repositories (same repo name in two orgs): no values are taken
  * one repository, several projects (FOO:pay and FOO_pay): each gets the values, flagged
Output: project key => {sof_code?, service_id?, repo, pattern, conflict?}.
"""

import argparse
import json
import re
from pathlib import Path

from tools.lib.common import load_yaml

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG = {
    "settings": "bootstrap.yaml",
    "sonarqube": ".bootstrap/raw/sonarqube/projects.json",
    "github": ".bootstrap/derived/github_properties.json",
    "out": ".bootstrap/derived/project_properties.json",
    "report": ".bootstrap/reports/match.md",
    # Defaults; bootstrap.yaml github.match overrides them.
    "match": {
        "ignore_case": True,
        "key_patterns": [
            r"^(?P<org>[^:]+):(?P<repo>[^:]+)$",  # <org>:<repo>
            r"^[A-Za-z0-9]+[:_](?P<repo>.+)$",    # FOO:<repo> / FOO_<repo>
            r"^(?P<repo>.+)$",                    # <repo>
        ],
    },
}
CONFLICT_MANY_REPOS = "Conflict: one project, several repositories (no values taken)"
CONFLICT_MANY_PROJECTS = "Conflict: one repository, several projects (values taken - check which is right)"


def candidates(key: str, repos_by_name: dict[str, list[str]], patterns: list[re.Pattern], ignore_case: bool) -> tuple[list[str], str | None]:
    """(repositories "org:repo" the key matches, the pattern that found them)."""
    for pat in patterns:
        m = pat.match(key)
        if not m:
            continue
        name = m["repo"].lower() if ignore_case else m["repo"]
        org = m.groupdict().get("org")
        hits = [r for r in repos_by_name.get(name, []) if org is None or r.split(":", 1)[0].lower() == org.lower()]
        if hits:
            return sorted(hits), pat.pattern
    return [], None


def match(project_keys: list[str], repos: dict[str, dict], cfg: dict) -> tuple[dict[str, dict], dict[str, list[str]]]:
    """Returns (project key => properties + match info, report sections)."""
    ignore_case = cfg.get("ignore_case", True)
    patterns = [re.compile(p) for p in cfg["key_patterns"]]
    repos_by_name: dict[str, list[str]] = {}
    for r in repos:
        name = r.split(":", 1)[-1]
        repos_by_name.setdefault(name.lower() if ignore_case else name, []).append(r)

    found = {k: candidates(k, repos_by_name, patterns, ignore_case) for k in project_keys}
    projects_per_repo: dict[str, list[str]] = {}
    for k, (hits, _) in found.items():
        if len(hits) == 1:
            projects_per_repo.setdefault(hits[0], []).append(k)

    out, report = {}, {"Matched": [], CONFLICT_MANY_REPOS: [], CONFLICT_MANY_PROJECTS: []}
    for k, (hits, pattern) in sorted(found.items()):
        if not hits:
            continue
        if len(hits) > 1:
            out[k] = {"conflict": f"matches {len(hits)} repositories: {', '.join(hits)}", "pattern": pattern}
            report[CONFLICT_MANY_REPOS].append(f"{k} -> {', '.join(hits)}")
            continue
        repo, others = hits[0], [x for x in projects_per_repo[hits[0]] if x != k]
        out[k] = {**repos[repo], "repo": repo, "pattern": pattern}
        if others:
            out[k]["conflict"] = f"repository {repo} also matched by {', '.join(others)}"
            report[CONFLICT_MANY_PROJECTS].append(f"{k} -> {repo} (also: {', '.join(others)})")
        else:
            report["Matched"].append(f"{k} -> {repo}  (pattern {pattern})")
    matched_repos = {r for hits, _ in found.values() for r in hits}
    report["GitHub repositories without a SonarQube project"] = sorted(r for r in repos if r not in matched_repos)
    report["SonarQube projects without a GitHub repository"] = sorted(k for k in project_keys if k not in out)
    return out, report


def self_test() -> None:
    cfg = CONFIG["match"]
    props = {"acme:pay": {"sof_code": "S1"}, "acme:Search": {"service_id": "7"}, "acme:gone": {"sof_code": "S2"},
             "acme:shop": {"service_id": "1"}, "other:shop": {"service_id": "2"},
             "acme:ledger": {"service_id": "3"}, "acme:my_lib": {"service_id": "4"}}
    keys = ["acme:pay", "acme:search", "legacy", "FOO_shop", "FOO:ledger", "BAR_ledger", "FOO_my_lib", "acme:other"]
    out, report = match(keys, props, cfg)
    assert out["acme:pay"] == {"sof_code": "S1", "repo": "acme:pay", "pattern": cfg["key_patterns"][0]}, out
    assert out["acme:search"]["service_id"] == "7", "case is ignored by default"
    assert out["FOO_my_lib"]["repo"] == "acme:my_lib", "FOO_ prefix; '_' inside the repo name stays"
    # same repo name in two orgs: flagged, no values (which one is right is unknown)
    assert "service_id" not in out["FOO_shop"] and "2 repositories" in out["FOO_shop"]["conflict"], out["FOO_shop"]
    # two keys for one repo: both flagged, both get the values
    assert out["FOO:ledger"]["service_id"] == "3" and "BAR_ledger" in out["FOO:ledger"]["conflict"], out["FOO:ledger"]
    assert "FOO:ledger" in out["BAR_ledger"]["conflict"]
    assert "acme:other" not in out and "legacy" not in out, out
    assert report["GitHub repositories without a SonarQube project"] == ["acme:gone"], report
    assert report["SonarQube projects without a GitHub repository"] == ["acme:other", "legacy"], report
    assert len(report[CONFLICT_MANY_REPOS]) == 1 and len(report[CONFLICT_MANY_PROJECTS]) == 2, report
    strict, _ = match(["acme:search"], props, {**cfg, "ignore_case": False})
    assert strict == {}, "ignore_case: false matches exactly"
    print("self-test ok")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("settings", "sonarqube", "github", "out", "report"):
        p.add_argument(f"--{name}", default=CONFIG[name], help="default: %(default)s")
    p.add_argument("--self-test", action="store_true", help="run built-in checks and exit")
    args = p.parse_args()
    if args.self_test:
        return self_test()

    settings = load_yaml(Path(args.settings)) if Path(args.settings).exists() else {}
    cfg = CONFIG["match"] | ((settings.get("github") or {}).get("match") or {})
    keys = [x["key"] for x in json.loads(Path(args.sonarqube).read_text())]
    matched, report = match(keys, json.loads(Path(args.github).read_text()), cfg)
    header = ["# GitHub -> SonarQube match", "", "Key patterns, in order (bootstrap.yaml github.match):", "",
              *[f"- `{x}`" for x in cfg["key_patterns"]], "", f"ignore_case: {cfg.get('ignore_case', True)}", "",
              "Conflicts are generated into projects/_conflict/ - fix the key, the repository or the pattern, then re-run.", ""]
    for path, text in ((args.out, json.dumps(matched, indent=1, sort_keys=True) + "\n"),
                       (args.report, "\n".join(header + [line for title, items in report.items()
                                                         for line in (f"## {title} ({len(items)})", "", *[f"- {i}" for i in items], "")]))):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(text)
    print(", ".join(f"{len(v)} {k.split(' (')[0].lower()}" for k, v in report.items()))
    print(f"-> {args.out}, {args.report}")


if __name__ == "__main__":
    main()
