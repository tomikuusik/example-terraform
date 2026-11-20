"""Match GitHub repositories to SonarQube projects, so a project gets its repository's
sof_code / service_id. Offline.

  uv run python -m bootstrap.transform.match_projects

1. Binding (strongest): a project with a GitHub binding in SonarQube belongs to that
   repository - the key is not looked at. Several projects bound to one repository
   (monorepo) are fine.
2. Key patterns, for projects without a binding: bootstrap.yaml github.match.key_patterns,
   regexes on the SonarQube key tried in order. The named group `repo` is compared with the
   repository name (ignoring upper/lower case unless github.match.ignore_case is false); an
   optional group `org` must also equal the repository's org. The first pattern that finds a
   repository decides. A clean pattern match carries `suggested_binding` ("org/repo"), which
   bootstrap/generate/config/ can turn into a real binding (add_matched_bindings, off by default).

Conflicts are kept, not dropped - every project is still generated, into projects/_conflict/
(bootstrap/generate/config/), and reports/match.md says what clashes:
  * one project, several repositories (same repo name in two orgs): no values are taken
  * one repository, several projects, not all of them bound: each gets the values, flagged
Output: project key => {sof_code?, service_id?, repo, via, conflict?, suggested_binding?}.
"""

import argparse
import json
import re
from pathlib import Path

from tools.lib.common import Json, keep_history, load_yaml

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG: Json = {
    "settings": "bootstrap/bootstrap.yaml",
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


def match(projects: list[Json], repos: dict[str, Json], cfg: Json) -> tuple[dict[str, Json], dict[str, list[str]]]:
    """Returns (project key => properties + match info, report sections)."""
    ignore_case = cfg.get("ignore_case", True)
    norm = (lambda s: s.lower()) if ignore_case else (lambda s: s)
    patterns = [re.compile(p) for p in cfg["key_patterns"]]
    repos_by_full = {norm(r): r for r in repos}
    repos_by_name: dict[str, list[str]] = {}
    for r in repos:
        repos_by_name.setdefault(norm(r.split(":", 1)[-1]), []).append(r)

    report: dict[str, list[str]] = {MATCHED: [], SUGGESTED: [], BOUND_ELSEWHERE: [], CONFLICT_MANY_REPOS: [], CONFLICT_MANY_PROJECTS: []}
    found: dict[str, tuple[list[str], str | None]] = {}  # key => (repositories, via)
    bindings = {p["key"]: p.get("binding") for p in projects}
    for p in projects:
        if bound := bound_repo(p):
            hit = repos_by_full.get(norm(bound))
            found[p["key"]] = ([hit] if hit else [], BINDING)
            if not hit:
                report[BOUND_ELSEWHERE].append(f"{p['key']} -> {bound.replace(':', '/', 1)}")
        else:
            found[p["key"]] = candidates(p["key"], repos_by_name, patterns, ignore_case)
    users: dict[str, list[tuple[str, str | None]]] = {}  # repository => [(key, via)]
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
        if others and not all(v == BINDING for _, v in users[repo]):  # all bound = monorepo, fine
            out[k]["conflict"] = f"repository {repo} also matched by {', '.join(others)}"
            report[CONFLICT_MANY_PROJECTS].append(f"{k} -> {repo} (also: {', '.join(others)})")
        elif via == BINDING:
            report[MATCHED].append(f"{k} -> {repo}")
        elif bindings.get(k):  # e.g. a GitLab binding: never suggest replacing it
            report[SUGGESTED].append(f"{k} -> {repo}  (pattern {via}; has a {(bindings[k] or {}).get('alm')} binding - no suggestion)")
        else:
            out[k]["suggested_binding"] = repo.replace(":", "/", 1)
            report[SUGGESTED].append(f"{k} -> {repo}  (pattern {via})")
    matched_repos = {r for hits, _ in found.values() for r in hits}
    report["GitHub repositories without a SonarQube project"] = sorted(r for r in repos if r not in matched_repos)
    report["SonarQube projects without a GitHub repository"] = sorted(p["key"] for p in projects if p["key"] not in out)
    return out, report


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("settings", "sonarqube", "github", "out", "report"):
        p.add_argument(f"--{name}", default=CONFIG[name], help="default: %(default)s")
    args = p.parse_args()
    settings = load_yaml(Path(args.settings)) if Path(args.settings).exists() else {}
    cfg = CONFIG["match"] | ((settings.get("github") or {}).get("match") or {})
    matched, report = match(json.loads(Path(args.sonarqube).read_text()), json.loads(Path(args.github).read_text()), cfg)
    header = ["# GitHub -> SonarQube match", "", "1. A GitHub binding in SonarQube decides.",
              "2. Otherwise the key patterns, in order (bootstrap.yaml github.match):", "",
              *[f"   - `{x}`" for x in cfg["key_patterns"]], "", f"ignore_case: {cfg.get('ignore_case', True)}", "",
              "Conflicts are generated into projects/_conflict/ - fix the key, the repository, the binding or the pattern, then re-run.",
              "Suggested bindings become real ones with add_matched_bindings: true (and manage_alm: true) in bootstrap.yaml.", ""]
    for path, text in ((args.out, json.dumps(matched, indent=1, sort_keys=True) + "\n"),
                       (args.report, "\n".join(header + [line for title, items in report.items()
                                                         for line in (f"## {title} ({len(items)})", "", *[f"- {i}" for i in items], "")]))):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(text)
    keep_history(Path(args.report))
    print(", ".join(f"{len(v)} {k.split(' (')[0].lower()}" for k, v in report.items()))
    print(f"-> {args.out}, {args.report}")


if __name__ == "__main__":
    main()
