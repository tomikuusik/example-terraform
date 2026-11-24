"""All steps in order: raw SonarQube data -> the data files and the root module variables."""

import sys

from bootstrap.generate.config import platform, projects
from bootstrap.generate.config.context import CLEANUP, CONFLICT, UNOWNED, Converter, platform_key
from tools.lib.common import Json


def convert(c: Converter) -> Json:
    gates = platform.gates(c)
    profiles = platform.profiles(c)
    platform.alm(c)
    platform.instance(c)
    template, standard = platform.conventions(c)

    # Every project is generated, so all of them can be imported - none may be missing.
    if unreadable := c.snap.get("unreadable.json", []):
        sys.exit(f"{len(unreadable)} project(s) the token cannot read ({', '.join(unreadable[:5])}, ...): "
                 "give it Browse on every project and fetch again")
    # SQ-48: a binding that can't be read would be dropped from the data, and so deleted by the apply.
    if bad := c.snap.get("unreadable_bindings.json", {}):
        sys.exit(f"{len(bad)} project binding(s) the token cannot read ({', '.join(f'{k}: {v}' for k, v in list(bad.items())[:3])}, ...): "
                 "use an admin's user token and fetch again (bootstrap/README.md, Troubleshooting)")
    folders: dict[str, list[Json]] = {}
    for p in sorted(c.snap["projects.json"], key=lambda x: x["key"]):
        folders.setdefault(projects.folder(c, p), []).append(projects.project(c, p, gates, profiles, standard))
    for name, members in sorted(folders.items()):
        # Shared values go to _defaults.yml only for service folders: a project moved out of
        # _cleanup / _unowned must not silently lose values it shared with its neighbours.
        factor = (c.cfg["factor_team_defaults"] and not name.startswith("_")
                  and len(members) >= c.cfg["min_projects_for_team_defaults"])
        c.emit(f"data/projects/{name}/_defaults.yml", projects.folder_defaults(c, members) if factor else {}, "folder_defaults")
        for p in members:
            base = f"data/projects/{name}/{p['key'].replace(':', '_')}"
            path = c.free(base, "__")  # e.g. "FOO:pay" and "FOO_pay" - the key is in the file, the name is cosmetic
            if path != f"{base}.yaml":
                c.note("File names", f"{p['key']}: {path} ({base}.yaml is taken by another key)")
            c.emit(path, p, "project")
    c.note("Folders", f"{len(folders.get(CLEANUP, []))} in {CLEANUP}, {len(folders.get(CONFLICT, []))} in {CONFLICT}, {len(folders.get(UNOWNED, []))} in {UNOWNED}, "
              f"{sum(len(v) for k, v in folders.items() if not k.startswith('_'))} in {sum(1 for k in folders if not k.startswith('_'))} service folders")

    platform.views(c)
    c.emit(platform_key("conventions"), {
        "permission_sets": dict(sorted(c.perm_sets.items())),
        "standard_groups": standard,
        "standard_tags": c.cfg["standard_tags"],
        "project_key_pattern": c.cfg["project_key_pattern"],
    }, "conventions")
    return {"permission_template_name": template} | ({"overlay": c.overlay} if c.overlay else {})
