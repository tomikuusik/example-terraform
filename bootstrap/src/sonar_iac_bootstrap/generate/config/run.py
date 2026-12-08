"""All steps in order: raw SonarQube data -> the data files and the root module variables."""

import sys
from collections import Counter

from sonar_iac.common import Json
from sonar_iac.hcl import ident
from sonar_iac_bootstrap.generate.config import platform, projects
from sonar_iac_bootstrap.generate.config.context import CLEANUP, CONFLICT, UNOWNED, Converter


def convert(c: Converter) -> Json:
    gates = platform.gates(c)
    profiles = platform.profiles(c)
    platform.alm(c)
    platform.instance(c)
    template, standard = platform.conventions(c)

    if unreadable := c.snap.get("unreadable.json", []):
        sys.exit(f"{len(unreadable)} project(s) the token cannot read ({', '.join(unreadable[:5])}, ...): "
                 "give it Browse on every project and fetch again")
    if bad := c.snap.get("unreadable_bindings.json", {}):
        sys.exit(f"{len(bad)} project binding(s) the token cannot read ({', '.join(f'{k}: {v}' for k, v in list(bad.items())[:3])}, ...): "
                 "use an admin's user token and fetch again (bootstrap/README.md, Troubleshooting)")
    folders: dict[str, list[Json]] = {}
    waiting: Counter[str] = Counter()
    known: set[str] = set()
    for p in sorted(c.snap["projects.json"], key=lambda x: x["key"]):
        key = p["key"]
        name = c.onboarded[key][0] if key in c.onboarded else projects.placement(c, p)[0]
        known |= {key, name}
        if key in c.onboarded and not c.force:
            continue
        if key not in c.onboarded and c.onboard is not None and not {key, name} & c.onboard:
            waiting[name] += 1
            continue
        if key not in c.onboarded:
            name = projects.folder(c, p)  # with the reason in the report
        folders.setdefault(name, []).append(projects.project(c, p, gates, profiles, standard))
    if c.onboard and (unknown := sorted(c.onboard - known)):
        sys.exit(f"ONBOARD: no project or folder {', '.join(unknown)} (a folder name such as s42 or _unowned, or a project key)")
    for name, n in sorted(waiting.items()):
        c.note("Not onboarded yet (ONBOARD=<folder or key> adds them)", f"{name}: {n} project(s)")
    on_disk = {f for f, _ in c.onboarded.values()}
    for name, members in sorted(folders.items()):
        joins = name in on_disk and not c.force
        if joins:  # its own values in full, a module name the folder does not use; FORCE=1 factors the team again
            taken = {m for f, m in c.onboarded.values() if f == name}
            for p in members:
                n, p["module"] = 1, ident(p["key"])
                while p["module"] in taken:
                    n += 1
                    p["module"] = f"{ident(p['key'])}_{n}"
                taken.add(p["module"])
        factor = (c.cfg["factor_team_defaults"] and not name.startswith("_") and not joins
                  and len(members) >= c.cfg["min_projects_for_team_defaults"])
        c.emit(f"data/projects/{name}/_team.yml", projects.team_defaults(c, members) if factor else {}, "team")
        for p in members:
            base = f"data/projects/{name}/{p['key'].replace(':', '_')}"
            path = c.free(base, "__")
            if path != f"{base}.yaml":
                c.note("File names", f"{p['key']}: {path} ({base}.yaml is taken by another key)")
            c.emit(path, p, "project")
    c.note("Folders", f"{len(folders.get(CLEANUP, []))} in {CLEANUP}, {len(folders.get(CONFLICT, []))} in {CONFLICT}, {len(folders.get(UNOWNED, []))} in {UNOWNED}, "
              f"{sum(len(v) for k, v in folders.items() if not k.startswith('_'))} in {sum(1 for k in folders if not k.startswith('_'))} service folders")

    platform.views(c)
    views_wait(c, {p["key"] for ms in folders.values() for p in ms} | set(c.onboarded))
    host = c.snap["instance.json"].get("host")
    return ({"sonar_host": host} if host else {}) | {
        "permission_template_name": template,
        "permission_sets": dict(sorted(c.perm_sets.items())),
        "standard_groups": standard,
        "standard_tags": c.cfg["standard_tags"],
        "project_key_pattern": c.cfg["project_key_pattern"],
    } | c.tfvars


def views_wait(c: Converter, managed: set[str]) -> None:
    """Drop the applications and portfolios that refer to a project not onboarded yet (var.projects would fail)."""
    apps = {k for k in c.files if k.startswith("data/applications/")}
    for path in sorted(apps) + sorted(k for k in c.files if k.startswith("data/portfolios/")):
        d = c.files[path][0]
        missing = sorted(set(d.get("projects", [])) - managed) + sorted(a for a in d.get("applications", []) if f"data/applications/{a}.yaml" not in c.files)
        if missing:
            del c.files[path]
            c.note("Views waiting for projects (onboard them, then generate again)", f"{path.split('/')[1][:-1]} {path.rsplit('/', 1)[1][:-5]}: {', '.join(missing[:5])}"
                   + (f" and {len(missing) - 5} more" if len(missing) > 5 else ""))
