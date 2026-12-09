"""Match GitHub repositories to SonarQube projects, so a project gets its repository's
sof_code / service_id. Offline.

  uv run sonar-iac-bootstrap transform-match

1. Binding (strongest): a project with a GitHub binding in SonarQube belongs to that
   repository - the key is not looked at. Several projects bound to one repository
   (monorepo) are fine.
2. Key patterns, for projects without a binding: bootstrap.yaml github.match.key_patterns,
   regexes on the SonarQube key tried in order. The named group `repo` is compared with the
   repository name (ignoring upper/lower case unless github.match.ignore_case is false); an
   optional group `org` must also equal the repository's org. The first pattern that finds a
   repository decides. A clean pattern match carries `suggested_binding` ("org/repo"), which
   sonar-iac-bootstrap generate-config can turn into a real binding (add_matched_bindings, off by default).

Conflicts are kept, not dropped - every project is still generated, into data/projects/_conflict/
(sonar-iac-bootstrap generate-config), and reports/match.md says what clashes:
  * one project, several repositories (same repo name in two orgs): no values are taken
  * one repository, several projects, not all of them bound: each gets the values, flagged
Output: project key => {sof_code?, service_id?, repo, via, conflict?, suggested_binding?}.
"""

import argparse
import json
import re
from pathlib import Path

from sonar_iac.command import Command
from sonar_iac.common import Json, keep_history
from sonar_iac.config import Config, ConfigError
from sonar_iac_bootstrap.settings import Match, settings_for, source
from sonar_iac_bootstrap.workspace import Workspace

BINDING = "binding"
MATCHED = "Matched by binding"
SUGGESTED = "Matched by key pattern, no binding yet (suggested_binding)"
BOUND_ELSEWHERE = "Bound to a GitHub repository that is not in the fetched data (no values)"
CONFLICT_MANY_REPOS = "Conflict: one project, several repositories (no values taken)"
CONFLICT_MANY_PROJECTS = "Conflict: one repository, several projects (values taken - check which is right)"


def bound_repo(project: Json) -> str | None:
    """"org:repo" of the project's GitHub binding, if it has one."""
    b = project.get("binding") or {}
    repo = b.get("repository") or ""
    return repo.replace("/", ":", 1) if b.get("alm") == "github" and "/" in repo else None


def candidates(key: str, repos_by_name: dict[str, list[str]], patterns: list[re.Pattern[str]], ignore_case: bool) -> tuple[list[str], str | None]:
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


def match(projects: list[Json], repos: dict[str, Json], cfg: Match) -> tuple[dict[str, Json], dict[str, list[str]]]:
    """Returns (project key => properties + match info, report sections)."""
    ignore_case = cfg.ignore_case
    norm = (lambda s: s.lower()) if ignore_case else (lambda s: s)
    patterns = [re.compile(p) for p in cfg.key_patterns]
    if bad := [p.pattern for p in patterns if "repo" not in p.groupindex]:
        raise ConfigError(f"github.match.key_patterns need a named group (?P<repo>...): {', '.join(bad)}")
    repos_by_full = {norm(r): r for r in repos}
    repos_by_name: dict[str, list[str]] = {}
    for r in repos:
        repos_by_name.setdefault(norm(r.split(":", 1)[-1]), []).append(r)

    report: dict[str, list[str]] = {MATCHED: [], SUGGESTED: [], BOUND_ELSEWHERE: [], CONFLICT_MANY_REPOS: [], CONFLICT_MANY_PROJECTS: []}
    found: dict[str, tuple[list[str], str | None]] = {}
    bindings = {p["key"]: p.get("binding") for p in projects}
    for p in projects:
        if bound := bound_repo(p):
            hit = repos_by_full.get(norm(bound))
            found[p["key"]] = ([hit] if hit else [], BINDING)
            if not hit:
                report[BOUND_ELSEWHERE].append(f"{p['key']} -> {bound.replace(':', '/', 1)}")
        else:
            found[p["key"]] = candidates(p["key"], repos_by_name, patterns, ignore_case)
    users: dict[str, list[tuple[str, str | None]]] = {}
    for k, (hits, via) in found.items():
        if len(hits) == 1:
            users.setdefault(hits[0], []).append((k, via))

    out = {}
    for k, (hits, via) in sorted(found.items()):
        if not hits:
            continue
        if len(hits) > 1:
            out[k] = {"conflict": f"matches {len(hits)} repositories: {', '.join(hits)}", "via": via}
            report[CONFLICT_MANY_REPOS].append(f"{k} -> {', '.join(hits)}")
            continue
        repo = hits[0]
        others = [x for x, _ in users[repo] if x != k]
        out[k] = {**repos[repo], "repo": repo, "via": via}
        if others and not all(v == BINDING for _, v in users[repo]):
            out[k]["conflict"] = f"repository {repo} also matched by {', '.join(others)}"
            report[CONFLICT_MANY_PROJECTS].append(f"{k} -> {repo} (also: {', '.join(others)})")
        elif via == BINDING:
            report[MATCHED].append(f"{k} -> {repo}")
        elif bindings.get(k):
            report[SUGGESTED].append(f"{k} -> {repo}  (pattern {via}; has a {(bindings[k] or {}).get('alm')} binding - no suggestion)")
        else:
            out[k]["suggested_binding"] = repo.replace(":", "/", 1)
            report[SUGGESTED].append(f"{k} -> {repo}  (pattern {via})")
    matched_repos = {r for hits, _ in found.values() for r in hits}
    report["GitHub repositories without a SonarQube project"] = sorted(r for r in repos if r not in matched_repos)
    report["SonarQube projects without a GitHub repository"] = sorted(p["key"] for p in projects if p["key"] not in out)
    return out, report


def arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--settings", help="bootstrap settings (default: bootstrap_settings of the configuration, bootstrap/bootstrap.yaml)")
    p.add_argument("--sonarqube", help="raw SonarQube projects (default: <bootstrap_dir>/<source environment>/raw/sonarqube/projects.json)")
    p.add_argument("--github", help="the GitHub properties (default: <bootstrap_dir>/<source environment>/derived/github_properties.json)")
    p.add_argument("--out", help="project key => properties (default: <bootstrap_dir>/<source environment>/derived/project_properties.json)")
    p.add_argument("--report", help="report file (default: <bootstrap_dir>/<source environment>/reports/match.md)")


def run(args: argparse.Namespace, config: Config) -> None:
    ws = Workspace.of(config, source(config, args.settings))
    cfg = settings_for(args.settings, config).github.match
    out = Path(args.out) if args.out else ws.project_properties
    report_file = Path(args.report) if args.report else ws.reports / "match.md"
    matched, report = match(json.loads((Path(args.sonarqube) if args.sonarqube else ws.snapshot / "projects.json").read_text()),
                            json.loads((Path(args.github) if args.github else ws.github_properties).read_text()), cfg)
    header = ["# GitHub -> SonarQube match", "", "1. A GitHub binding in SonarQube decides.",
              "2. Otherwise the key patterns, in order (bootstrap.yaml github.match):", "",
              *[f"   - `{x}`" for x in cfg.key_patterns], "", f"ignore_case: {cfg.ignore_case}", "",
              "Conflicts are generated into data/projects/_conflict/ - fix the key, the repository, the binding or the pattern, then re-run.",
              "Suggested bindings become real ones with add_matched_bindings: true in bootstrap.yaml.", ""]
    for path, text in ((out, json.dumps(matched, indent=1, sort_keys=True) + "\n"),
                       (report_file, "\n".join(header + [line for title, items in report.items()
                                                         for line in (f"## {title} ({len(items)})", "", *[f"- {i}" for i in items], "")]))):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    keep_history(report_file)
    print(", ".join(f"{len(v)} {k.split(' (')[0].lower()}" for k, v in report.items()))
    print(f"-> {out}, {report_file}")


COMMAND = Command("transform-match", "Match GitHub repositories to SonarQube projects (binding, then key patterns)", arguments, run, __doc__)
