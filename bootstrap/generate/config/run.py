"""All steps in order: raw SonarQube data -> the data files and the root module variables."""

import sys

from bootstrap.generate.config import platform, projects
from bootstrap.generate.config.context import CLEANUP, CONFLICT, UNOWNED, Converter
from tools.lib.common import Json


def convert(c: Converter) -> Json:
    inst = c.snap["instance.json"]
    gates = platform.gates(c)
    custom = platform.rules(c)
    profiles = platform.profiles(c, custom)
    platform.alm(c)
    platform.instance(c)
    template, standard = platform.conventions(c)

    # Every project is generated, so all of them can be imported - none may be missing.
    if unreadable := c.snap.get("unreadable.json", []):
        sys.exit(f"{len(unreadable)} project(s) the token cannot read ({', '.join(unreadable[:5])}, ...): "
                 "give it Browse on every project and fetch again")
    folders: dict[str, list[Json]] = {}
    for p in sorted(c.snap["projects.json"], key=lambda x: x["key"]):
        folders.setdefault(projects.folder(c, p), []).append(projects.project(c, p, gates, profiles, standard))
    for name, members in sorted(folders.items()):
        # Shared values go to _team.yml only for service folders: a project moved out of
        # _cleanup / _unowned must not silently lose values it shared with its neighbours.
        factor = (c.cfg["factor_team_defaults"] and not name.startswith("_")
                  and len(members) >= c.cfg["min_projects_for_team_defaults"])
        c.emit(f"projects/{name}/_team.yml", projects.team_defaults(c, members) if factor else {}, "team")
        for p in members:
            base = f"projects/{name}/{p['key'].replace(':', '_')}"
            path = c.free(base, "__")  # e.g. "FOO:pay" and "FOO_pay" - the key is in the file, the name is cosmetic
            if path != f"{base}.yaml":
                c.note("File names", f"{p['key']}: {path} ({base}.yaml is taken by another key)")
            c.emit(path, p, "project")
    c.note("Folders", f"{len(folders.get(CLEANUP, []))} in {CLEANUP}, {len(folders.get(CONFLICT, []))} in {CONFLICT}, {len(folders.get(UNOWNED, []))} in {UNOWNED}, "
              f"{sum(len(v) for k, v in folders.items() if not k.startswith('_'))} in {sum(1 for k in folders if not k.startswith('_'))} service folders")

    platform.views(c)
    c.emit("config/conventions.yaml", {
        "permission_sets": dict(sorted(c.perm_sets.items())),
        "standard_groups": standard,
        "standard_tags": c.cfg["standard_tags"],
        "project_key_pattern": c.cfg["project_key_pattern"],
    }, "conventions")
    return {"permission_template_name": template, "edition": inst["edition"]}
