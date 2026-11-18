"""Generate the data files (config/, projects/) from the raw SonarQube data, plus the
variables of the root module. Offline - no SonarQube access.

  uv run python -m tools.generate.config
  uv run python -m tools.generate.config --self-test

Inputs: raw SonarQube data (tools/fetch/sonarqube.py) and, if present, the per-project
sof_code / service_id (tools/transform/match_projects.py). Folders: projects/s<service_id>/,
projects/_cleanup/ (no analysis within cleanup_after_days), projects/_conflict/ (the GitHub match
is ambiguous - see reports/match.md), projects/_unowned/ (no GitHub repository, or one without
service_id). Every project is generated. Settings: bootstrap.yaml.
Everything that cannot be expressed in the data files is listed in .bootstrap/reports/config.md -
read it before planning.
"""

import argparse
import csv
import json
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from tools.lib.common import keep_history, dump_yaml, load_yaml

# ---------------------------------------------------------------- config (CLI flags override)
CONFIG = {
    "snapshot": ".bootstrap/raw/sonarqube",
    "properties": ".bootstrap/derived/project_properties.json",  # optional
    "out": ".",
    "env_dir": "environments/main",
    "settings": "bootstrap.yaml",
    "report": ".bootstrap/reports/config.md",
}
# Used for every key bootstrap.yaml does not set (see the comments there).
DEFAULTS = {
    "cleanup_after_days": 180,
    "project_key_pattern": r"^\S+$",
    "permission_set_names": {
        "admin": ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"],
        "developer": ["codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"],
        "reader": ["codeviewer", "user"],
        "scanner": ["codeviewer", "scan", "user"],
    },
    "ignore_groups": ["Anyone"],
    "standard_tags": [],
    "factor_team_defaults": True,
    "min_projects_for_team_defaults": 2,
    "manage_alm": False,
    # Write a GitHub binding into projects that have none but were matched to a repository by
    # key pattern (suggested_binding, tools/transform/match_projects.py). Needs manage_alm.
    "add_matched_bindings": False,
    "matched_binding_alm": None,  # GitHub integration key; None = the only GitHub integration
    # Projects whose standard-group permissions differ from the default template (older
    # template, manual changes): false = keep their current permissions (written per project),
    # true = give them the standard ones, so a change in conventions.yaml reaches every project.
    "follow_standard_permissions": False,
    "skip_settings": ["sonar.core.id", "sonar.core.startTime"],
}
# Folders: s<service_id> per service; the two below collect projects that need a decision.
CLEANUP = "_cleanup"  # no analysis within cleanup_after_days (or never analyzed)
CONFLICT = "_conflict"  # ambiguous GitHub match (tools/transform/match_projects.py): fix it by hand
UNOWNED = "_unowned"  # no matching GitHub repository, or one without service_id
HEADER = "# Generated from SonarQube by tools/generate/config.py - edit freely afterwards.\n"
# Same as modules/project-factory property_tag_prefixes: these tags come from the fields.
PROPERTY_TAG_PREFIXES = {"sof_code": "sof-", "service_id": "service-"}
IMPLICIT_PUBLIC = {"user", "codeviewer"}  # implicit for everyone on public projects
DATA_DIRS = ["projects", *(f"config/{d}" for d in ("quality_gates", "quality_profiles", "rules", "alm", "applications", "portfolios"))]


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "unnamed"


def clean_folder(name: str) -> str:
    return re.sub(r"[^a-z0-9_]", "_", name.lower())


class Converter:
    def __init__(self, snap: dict, cfg: dict, properties: dict | None = None):
        self.snap, self.cfg = snap, cfg
        self.properties = properties or {}  # matched project key => {sof_code?, service_id?}
        fetched = snap["instance.json"].get("fetched_at")  # "recent" is relative to the fetch
        self.now = datetime.fromisoformat(fetched) if fetched else datetime.now(timezone.utc)
        self.files: dict[str, tuple[object, str]] = {}  # relative path -> (data, schema path)
        self.report: dict[str, list[str]] = {}
        self.perm_sets = {name: sorted(p) for name, p in cfg["permission_set_names"].items()}
        self.creator_perms: set[str] = set()  # what the default template grants the project creator
        # The provider splits association IDs on "/": a gate / profile whose name contains one
        # cannot be associated (read fails: "Project '...' not found"). (kind, name, language) -> keys
        self.needs_rename: dict[tuple[str, str, str], list[str]] = {}

    def note(self, section: str, line: str) -> None:
        self.report.setdefault(section, []).append(line)

    def emit(self, path: str, data, schema: str) -> None:
        depth = "../" * path.count("/")
        self.files[path] = (data, f"{depth}schemas/{schema}.schema.json")

    def set_name(self, perms) -> str:
        perms = sorted(set(perms))
        for name, p in self.perm_sets.items():
            if p == perms:
                return name
        name = "set-" + "-".join(perms)
        self.perm_sets[name] = perms
        return name

    # ------------------------------------------------------------ instance-wide
    def gates(self) -> dict[str, str]:
        """Managed gate name -> slug."""
        names = {}
        for g in self.snap["quality_gates.json"]:
            if g.get("isBuiltIn"):
                continue
            s = slug(g["name"])
            names[g["name"]] = s
            data = {"name": g["name"], "is_default": bool(g.get("isDefault")),
                    # Sorted by metric: the provider reads conditions back in that order.
                    "conditions": [{"metric": c["metric"], "op": c["op"], "threshold": c["error"]}
                                   for c in sorted(g["conditions"], key=lambda c: c["metric"])]}
            if editors := self.editors(g):
                data["editors"] = editors
            self.emit(f"config/quality_gates/{s}.yaml", data, "quality_gate")
        return names

    def editors(self, obj: dict) -> dict:
        out = {}
        if groups := sorted(x["name"] for x in obj.get("groups") or []):
            out["groups"] = groups
        if users := sorted(x["login"] for x in obj.get("users") or []):
            out["users"] = users
        return out

    def rules(self) -> set[str]:
        """Custom rules; returns their rule keys."""
        keys = set()
        for r in self.snap["rules.json"]:
            custom_key = r["key"].split(":", 1)[1]
            if not re.fullmatch(r"[a-z0-9_]+", custom_key):
                self.note("Not managed", f"custom rule {r['key']}: key must be a-z, 0-9, _ (config/rules/ file name)")
                continue
            data = {"name": r["name"], "template_key": r["templateKey"], "markdown_description": r.get("mdDesc") or r["name"],
                    "severity": r.get("severity"), "type": r.get("type"), "status": r.get("status")}
            if params := {p["key"]: p["defaultValue"] for p in r.get("params", []) if p.get("defaultValue") is not None}:
                data["params"] = params
            self.emit(f"config/rules/{custom_key}.yaml", {k: v for k, v in data.items() if v is not None}, "rule")
            keys.add(r["key"])
        return keys

    def profiles(self, custom_rules: set[str]) -> dict[tuple[str, str], str]:
        """(language, managed profile name) -> slug."""
        by_key = {p["key"]: p for p in self.snap["quality_profiles.json"]}
        names = {}
        for p in by_key.values():
            if p["isBuiltIn"]:
                continue
            s = slug(p["name"])
            names[(p["language"], p["name"])] = s
            own = p.get("active_rules", {})
            parent = by_key.get(p.get("parentKey") or "", {}).get("active_rules", {})
            activate = {}
            for rule, a in sorted(own.items()):
                if a["inherit"] == "INHERITED":
                    continue
                entry = {}
                if a["severity"] != a["default_severity"] and rule not in custom_rules:
                    entry["severity"] = a["severity"]
                if rule not in custom_rules and (params := {k: v for k, v in a["params"].items() if v != a["default_params"].get(k)}):
                    entry["params"] = params
                activate[rule] = entry
            data = {"name": p["name"], "language": p["language"]}
            if p.get("parentName"):
                data["parent"] = p["parentName"]
            data["is_default"] = bool(p["isDefault"])
            data["rules"] = {"activate": activate, "deactivate": sorted(set(parent) - set(own))}
            if editors := self.editors(p):
                data["editors"] = editors
            self.emit(f"config/quality_profiles/{p['language']}/{s}.yaml", data, "quality_profile")
        return names

    def alm(self) -> None:
        for kind, items in self.snap["alm.json"].items():
            for a in items:
                if kind != "github":
                    self.note("Not managed", f"DevOps integration {a['key']} ({kind}) - only GitHub is supported")
                elif not self.cfg["manage_alm"]:
                    self.note("Not managed", f"GitHub integration {a['key']} - manage_alm is false")
                else:
                    self.emit(f"config/alm/{a['key']}.yaml", {"url": a.get("url", ""), "app_id": a.get("appId"), "client_id": a.get("clientId")}, "alm")
                    self.note("Secrets to provide", f"TF_VAR_alm_secrets[\"{a['key']}\"] (client_secret, private_key, webhook_secret)")

    def instance(self) -> None:
        inst = self.snap["instance.json"]
        settings = {}
        for s in inst["settings"]:
            if s.get("inherited") or s["key"] in self.cfg["skip_settings"]:
                continue
            if "value" not in s:
                self.note("Not managed", f"global setting {s['key']}: multi-value settings are not modelled")
            elif not re.match(r"^(sonar|provisioning)\.", s["key"]):
                self.note("Not managed", f"global setting {s['key']}: key outside sonar.* / provisioning.*")
            else:
                settings[s["key"]] = s["value"]
        data = {"settings": settings, "secured_settings": sorted(inst.get("secured_set", []))}
        for key in data["secured_settings"]:
            self.note("Secrets to provide", f"TF_VAR_secured_settings[\"{key}\"] - the API never returns the value")
        if ncp := inst.get("new_code_period"):
            data["new_code_period"] = {k: ncp[k] for k in ("type", "value") if ncp.get(k)}
        if plugins := sorted(p["key"] for p in inst.get("plugins", [])):
            data["plugins"] = plugins
        self.emit("config/instance.yaml", data, "instance")

    def conventions(self) -> tuple[str, dict[str, str]]:
        """Default project template name, standard groups (group -> set name)."""
        perms = self.snap["permissions.json"]
        tid = next((d["templateId"] for d in perms["defaults"] if d["qualifier"] == "TRK"), None)
        tpl = next(t for t in perms["templates"] if t["id"] == tid)
        standard = {}
        for g in tpl["groups"]:
            if g["name"] in self.cfg["ignore_groups"]:
                self.note("Not managed", f"template '{tpl['name']}': group {g['name']} ({', '.join(g['permissions'])})")
            else:
                standard[g["name"]] = self.set_name(g["permissions"])
        for u in tpl["users"]:
            self.note("Not managed", f"template '{tpl['name']}': user {u['login']} ({', '.join(u['permissions'])}) - templates only grant to groups here")
        self.creator_perms = {x["key"] for x in tpl.get("permissions", []) if x.get("withProjectCreator")}
        if self.creator_perms:
            self.note("Not managed", f"template '{tpl['name']}': project creator gets {', '.join(sorted(self.creator_perms))} - "
                      "these per-project creator grants are left as they are")
        if tpl.get("projectKeyPattern"):
            self.note("Not managed", f"template '{tpl['name']}': projectKeyPattern {tpl['projectKeyPattern']}")
        for t in perms["templates"]:
            if t["id"] != tid:
                self.note("Not managed", f"permission template '{t['name']}' (only the default one is modelled)")
        return tpl["name"], standard

    # ------------------------------------------------------------ projects
    def folder(self, p: dict) -> str:
        """_cleanup, _conflict, _unowned, s<service_id> - first wins (a stale project is a cleanup candidate even if owned)."""
        key, last = p["key"], p.get("lastAnalysisDate")
        if last is None:
            self.note("Folder _cleanup", f"{key}: never analyzed")
            return CLEANUP
        age = (self.now - datetime.strptime(last, "%Y-%m-%dT%H:%M:%S%z")).days
        if age > self.cfg["cleanup_after_days"]:
            self.note("Folder _cleanup", f"{key}: last analysis {last[:10]} ({age} days before the fetch)")
            return CLEANUP
        props = self.properties.get(key)
        if props and props.get("conflict"):
            self.note("Folder _conflict", f"{key}: {props['conflict']}")
            return CONFLICT
        if props is None:
            self.note("Folder _unowned", f"{key}: no matching GitHub repository (reports/match.md)")
            return UNOWNED
        if not props.get("service_id"):
            self.note("Folder _unowned", f"{key}: GitHub repository has no service_id")
            return UNOWNED
        return clean_folder("s" + props["service_id"])

    def project(self, p: dict, gates: dict, profiles: dict, standard: dict[str, str]) -> dict:
        key = p["key"]
        props = self.properties.get(key, {})
        d = {"key": key, "name": p["name"], **{f: props[f] for f in PROPERTY_TAG_PREFIXES if f in props}}
        public = p.get("visibility") == "public"
        if public:
            d["visibility"] = "public"
        # Tags the factory derives from sof_code / service_id are not repeated in `tags`.
        derived = {re.sub(r"[^a-z0-9._+#-]", "-", f"{prefix}{d[f]}".lower()) for f, prefix in PROPERTY_TAG_PREFIXES.items() if f in d}
        if tags := sorted(set(p.get("tags", [])) - set(self.cfg["standard_tags"]) - derived):
            d["tags"] = tags
        gate = p["quality_gate"]
        if not gate.get("default"):
            if "/" in gate["name"]:
                self.needs_rename.setdefault(("quality_gate", gate["name"], ""), []).append(key)
                self.note("Left as is", f"{key}: gate '{gate['name']}' contains '/' - rename it (reports/needs_rename.csv)")
            elif gate["name"] in gates:
                d["quality_gate"] = gates[gate["name"]]
            else:
                self.note("Left as is", f"{key}: built-in gate '{gate['name']}' (assignment not managed)")
        for prof in p["quality_profiles"]:
            if prof["isDefault"]:
                continue
            if "/" in prof["name"]:
                self.needs_rename.setdefault(("quality_profile", prof["name"], prof["language"]), []).append(key)
                self.note("Left as is", f"{key}: profile '{prof['name']}' ({prof['language']}) contains '/' - rename it (reports/needs_rename.csv)")
            elif (prof["language"], prof["name"]) in profiles:
                d.setdefault("quality_profiles", {})[prof["language"]] = profiles[(prof["language"], prof["name"])]
            else:
                self.note("Left as is", f"{key}: built-in profile '{prof['name']}' ({prof['language']}) (assignment not managed)")

        implicit = IMPLICIT_PUBLIC if public else set()
        groups = {g["name"]: set(g["permissions"]) | implicit for g in p["groups"] if g["name"] not in self.cfg["ignore_groups"]}
        # A standard group with its standard permissions comes from data_merges - not written.
        follow = self.cfg["follow_standard_permissions"]
        differs = {g: perms for g, perms in groups.items() if g in standard and perms != set(self.perm_sets[standard[g]]) | implicit}
        missing = sorted(g for g in standard if g not in groups)
        if follow:
            for g, perms in sorted(differs.items()):
                self.note("Permissions set to the standard", f"{key}: {g}: {', '.join(sorted(perms))} -> {standard[g]}")
            for g in missing:
                self.note("Permissions set to the standard", f"{key}: {g}: (none) -> {standard[g]}")
        elif differs or missing:
            self.note("Permissions differ from the standard (kept)",
                      f"{key}: " + "; ".join([f"{g}: {', '.join(sorted(perms))}" for g, perms in sorted(differs.items())] + [f"{g}: (none)" for g in missing]))
        if roles := {g: self.set_name(perms) for g, perms in sorted(groups.items()) if g not in standard or (g in differs and not follow)}:
            d["group_roles"] = roles
        if missing and not follow:
            d["exclude_standard_groups"] = missing
        users = {}
        for u in p["users"]:
            perms = set(u["permissions"]) | implicit
            if self.creator_perms and perms == self.creator_perms | implicit:
                self.note("Left as is", f"{key}: user {u['login']} - the template's project-creator grant (not managed)")
            else:
                users[u["login"]] = self.set_name(perms)
        if users:
            d["user_roles"] = dict(sorted(users.items()))

        settings = {}
        for s in p["settings"]:
            if "value" not in s or not s["key"].startswith("sonar.") or s["key"].endswith(".secured"):
                self.note("Not managed", f"{key}: setting {s['key']} (multi-value, secured or outside sonar.*)")
            else:
                settings[s["key"]] = s["value"]
        if settings:
            d["settings"] = settings
        links = {}
        for link in p["links"]:
            if not link.get("name") or link["name"] in links:
                self.note("Not managed", f"{key}: link {link.get('name') or link.get('type')} (unnamed or duplicate name)")
            else:
                links[link["name"]] = link["url"]
        if links:
            d["links"] = links
        main = next((b["name"] for b in p["branches"] if b.get("isMain")), "main")
        if main != "main":
            d["main_branch"] = main
        ncp = p.get("new_code_period")
        if ncp and not ncp.get("inherited"):
            d["new_code_period"] = {k: ncp[k] for k in ("type", "value") if ncp.get(k)}
        if b := p.get("binding"):
            if b.get("alm") != "github":
                self.note("Left as is", f"{key}: {b.get('alm')} binding to {b.get('key')} (only GitHub is supported)")
            elif self.cfg["manage_alm"]:
                d["binding"] = {"alm": b["key"], "repository": b.get("repository", "")}
                if b.get("monorepo") is not None:
                    d["binding"]["monorepo"] = b["monorepo"]
                if b.get("summaryCommentEnabled") is not None:
                    d["binding"]["summary_comment_enabled"] = b["summaryCommentEnabled"]
            else:
                self.note("Left as is", f"{key}: GitHub binding to {b.get('key')} (manage_alm is false)")
        elif self.cfg["add_matched_bindings"] and (repo := self.properties.get(key, {}).get("suggested_binding")):
            alm = self.cfg["matched_binding_alm"] or self.only_github_alm()
            if not self.cfg["manage_alm"]:
                self.note("Bindings not added", f"{key}: {repo} - add_matched_bindings needs manage_alm: true")
            elif not alm:
                self.note("Bindings not added", f"{key}: {repo} - set matched_binding_alm (no single GitHub integration)")
            else:
                d["binding"] = {"alm": alm, "repository": repo}
                self.note("Bindings added from the match", f"{key}: {repo} (new - the plan creates it)")
        return d

    def only_github_alm(self) -> str | None:
        keys = [a["key"] for a in self.snap["alm.json"].get("github", [])]
        return keys[0] if len(keys) == 1 else None

    def team_defaults(self, projects: list[dict]) -> dict:
        """Values every project of the folder shares; removed from the projects."""
        team = {}
        for k in ("visibility", "quality_gate", "main_branch", "new_code_period"):
            vals = [p.get(k) for p in projects]
            if vals[0] is not None and all(v == vals[0] for v in vals):
                team[k] = vals[0]
        for k in ("quality_profiles", "group_roles", "user_roles", "settings"):
            common = list(projects[0].get(k, {}).items())  # (key, value) pairs, order kept
            for p in projects[1:]:
                common = [i for i in common if i in p.get(k, {}).items()]
            if common:
                team[k] = dict(common)
        for k in ("tags", "exclude_standard_groups"):
            common = set(projects[0].get(k, []))
            for p in projects[1:]:
                common &= set(p.get(k, []))
            if common:
                team[k] = sorted(common)
        for p in projects:
            for k, v in team.items():
                if isinstance(v, dict):
                    p[k] = {x: y for x, y in p[k].items() if x not in v}
                elif isinstance(v, list):
                    p[k] = [x for x in p[k] if x not in v]
                else:
                    p.pop(k)
                if p.get(k) in ({}, []):
                    p.pop(k)
        return team

    def views(self, edition: str) -> None:
        for a in self.snap.get("applications.json", []):
            self.emit(f"config/applications/{a['key']}.yaml", {
                "name": a["name"], "description": a.get("description", ""), "visibility": a.get("visibility", "private"),
                "tags": a.get("tags", []), "projects": sorted(p["key"] for p in a.get("projects", []))}, "application")
        for v in self.snap.get("portfolios.json", []):
            data = {"name": v["name"], "description": v.get("desc") or v.get("description") or "",
                    "visibility": v.get("visibility", "private"), "selection_mode": v.get("selectionMode", "NONE")}
            if v.get("regexp"):
                data["regexp"] = v["regexp"]
            if v.get("tags"):
                data["tags"] = v["tags"]
            if v.get("selectedProjects"):
                data["projects"] = sorted(x.get("projectKey", x.get("key")) for x in v["selectedProjects"])
            if v.get("subViews"):
                self.note("Not managed", f"portfolio {v['key']}: sub-portfolios")
            self.emit(f"config/portfolios/{v['key']}.yaml", data, "portfolio")

    # ------------------------------------------------------------ all
    def run(self) -> dict:
        inst = self.snap["instance.json"]
        gates = self.gates()
        custom = self.rules()
        profiles = self.profiles(custom)
        self.alm()
        self.instance()
        template, standard = self.conventions()

        # Every project is generated, so all of them can be imported - none may be missing.
        if unreadable := self.snap.get("unreadable.json", []):
            sys.exit(f"{len(unreadable)} project(s) the token cannot read ({', '.join(unreadable[:5])}, ...): "
                     "give it Browse on every project and fetch again")
        folders: dict[str, list[dict]] = {}
        for p in sorted(self.snap["projects.json"], key=lambda x: x["key"]):
            folders.setdefault(self.folder(p), []).append(self.project(p, gates, profiles, standard))
        for folder, projects in sorted(folders.items()):
            # Shared values go to _team.yml only for service folders: a project moved out of
            # _cleanup / _unowned must not silently lose values it shared with its neighbours.
            factor = (self.cfg["factor_team_defaults"] and not folder.startswith("_")
                      and len(projects) >= self.cfg["min_projects_for_team_defaults"])
            self.emit(f"projects/{folder}/_team.yml", self.team_defaults(projects) if factor else {}, "team")
            for p in projects:
                base, n = f"projects/{folder}/{p['key'].replace(':', '_')}", 1
                path = f"{base}.yaml"
                while path in self.files:  # e.g. "FOO:pay" and "FOO_pay" - the key is in the file, the name is cosmetic
                    n += 1
                    path = f"{base}__{n}.yaml"
                if n > 1:
                    self.note("File names", f"{p['key']}: {path} ({base}.yaml is taken by another key)")
                self.emit(path, p, "project")
        self.note("Folders", f"{len(folders.get(CLEANUP, []))} in {CLEANUP}, {len(folders.get(CONFLICT, []))} in {CONFLICT}, {len(folders.get(UNOWNED, []))} in {UNOWNED}, "
                  f"{sum(len(v) for k, v in folders.items() if not k.startswith('_'))} in {sum(1 for k in folders if not k.startswith('_'))} service folders")

        self.views(inst["edition"])
        self.emit("config/conventions.yaml", {
            "permission_sets": dict(sorted(self.perm_sets.items())),
            "standard_groups": standard,
            "standard_tags": self.cfg["standard_tags"],
            "project_key_pattern": self.cfg["project_key_pattern"],
        }, "conventions")
        return {"permission_template_name": template, "edition": inst["edition"]}


def write(conv: Converter, tfvars: dict, out: Path, env_dir: Path, report: Path, force: bool) -> None:
    # The skeleton (config/conventions.yaml, config/instance.yaml) may be overwritten; real data only with --force.
    existing = [*(out / "projects").rglob("*.y*ml"), *(out / "config").glob("*/**/*.yaml")]
    if existing and not force:
        sys.exit(f"{out} already has data files ({existing[0]}, ...) - use --force to overwrite file by file")
    # The full layout, so people (and generate/schemas.py) can add files to empty folders too.
    for d in DATA_DIRS:
        (out / d).mkdir(parents=True, exist_ok=True)
        if not any((out / d).iterdir()):
            (out / d / ".gitkeep").touch()
    for rel, (data, schema) in conv.files.items():
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(dump_yaml(data, schema, HEADER))
    (out / env_dir).mkdir(parents=True, exist_ok=True)
    (out / env_dir / "terraform.auto.tfvars.json").write_text(json.dumps(tfvars, indent=2) + "\n")
    lines = ["# Generation report", "", "From tools/generate/config.py. Nothing listed here is changed by OpenTofu.", ""]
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


def load_settings(path: str | None) -> dict:
    """DEFAULTS, overridden by the keys the settings file sets (its github: section is ignored here)."""
    return DEFAULTS | (load_yaml(Path(path)) if path and Path(path).exists() else {})


def self_test() -> None:
    recent = "2026-11-01T10:00:00+0000"
    proj = lambda key, **kw: {"key": key, "name": key, "visibility": "private", "tags": [], "quality_gate": {"name": "Sonar way", "default": True},  # noqa: E731
                              "quality_profiles": [], "groups": [{"name": "Devs", "permissions": ["codeviewer", "user"]}], "users": [],
                              "settings": [], "links": [], "branches": [{"name": "main", "isMain": True}], "new_code_period": None,
                              "binding": None, "lastAnalysisDate": recent} | kw
    snap = {
        "instance.json": {"edition": "developer", "fetched_at": "2026-11-18T00:00:00+00:00",
                          "settings": [{"key": "sonar.core.id", "value": "x"}, {"key": "sonar.a", "value": "1"}],
                          "secured_set": ["sonar.x.secured"], "new_code_period": {"type": "PREVIOUS_VERSION"}, "plugins": []},
        "permissions.json": {"defaults": [{"qualifier": "TRK", "templateId": "t1"}], "templates": [
            {"id": "t1", "name": "Default template", "groups": [{"name": "Admins", "permissions": ["admin", "user"]}], "users": []}]},
        "quality_gates.json": [{"name": "Sonar way", "isBuiltIn": True, "conditions": []},
                               {"name": "Strict Gate", "isDefault": False, "conditions": [{"metric": "coverage", "op": "LT", "error": "80"}], "groups": [], "users": []}],
        "quality_profiles.json": [
            {"key": "p0", "name": "Sonar way", "language": "java", "isBuiltIn": True, "isDefault": True,
             "active_rules": {"java:A": {}, "java:B": {}}},
            {"key": "p1", "name": "My Java", "language": "java", "isBuiltIn": False, "isDefault": False, "parentKey": "p0", "parentName": "Sonar way",
             "active_rules": {"java:A": {"inherit": "INHERITED"},
                              "java:C": {"inherit": "NONE", "severity": "MAJOR", "default_severity": "MINOR", "params": {"max": "5"}, "default_params": {"max": "9"}}}}],
        "rules.json": [], "alm.json": {"github": [{"key": "gh", "url": "u", "appId": "1", "clientId": "c"}], "gitlab": [{"key": "gl"}]},
        "projects.json": [
            proj("org:one", quality_gate={"name": "Strict Gate", "default": False}, tags=["x", "y", "sof-s1"],
                 quality_profiles=[{"language": "java", "name": "My Java", "isDefault": False}]),
            proj("org:two", tags=["x"], users=[{"login": "ci", "permissions": ["scan", "user", "codeviewer"]}]),
            proj("org:old", lastAnalysisDate="2025-01-01T00:00:00+0000"),
            proj("org:never", lastAnalysisDate=None),
            proj("org:nosvc", tags=["x"]),
            proj("FOO_dup"),
            proj("FOO:dup"),
            proj("lonely", groups=[{"name": "Admins", "permissions": ["admin", "user"]}], visibility="public", tags=["x"],
                 branches=[{"name": "master", "isMain": True}], binding={"alm": "github", "key": "gh", "repository": "o/r", "monorepo": False}),
        ],
    }
    props = {"org:one": {"sof_code": "S1", "service_id": "42", "suggested_binding": "org/one"}, "org:two": {"service_id": "42"},
             "org:old": {"service_id": "42"}, "org:nosvc": {"sof_code": "S9"},
             "FOO_dup": {"service_id": "42", "repo": "org:dup", "conflict": "repository org:dup also matched by FOO:dup"},
             "FOO:dup": {"service_id": "42", "repo": "org:dup", "conflict": "repository org:dup also matched by FOO_dup"}}
    conv = Converter(snap, load_settings(None), props)
    tfvars = conv.run()
    f = {k: v[0] for k, v in conv.files.items()}
    assert tfvars == {"permission_template_name": "Default template", "edition": "developer"}, tfvars
    assert f["config/instance.yaml"]["settings"] == {"sonar.a": "1"}, f["config/instance.yaml"]
    assert f["config/quality_profiles/java/my-java.yaml"]["rules"] == {
        "activate": {"java:C": {"severity": "MAJOR", "params": {"max": "5"}}}, "deactivate": ["java:B"]}
    # folders: s<service_id>; stale or never analyzed -> _cleanup (even with a service_id); ambiguous match -> _conflict
    # (still generated, values kept where known); no repo / no service_id -> _unowned
    projects = sorted(k for k in f if k.startswith("projects/") and not k.endswith("_team.yml"))
    assert projects == ["projects/_cleanup/org_never.yaml", "projects/_cleanup/org_old.yaml", "projects/_conflict/FOO_dup.yaml", "projects/_conflict/FOO_dup__2.yaml",
                        "projects/_unowned/lonely.yaml",
                        "projects/_unowned/org_nosvc.yaml", "projects/s42/org_one.yaml", "projects/s42/org_two.yaml"], projects
    assert f["projects/s42/_team.yml"] == {"tags": ["x"], "group_roles": {"Devs": "reader"}, "exclude_standard_groups": ["Admins"]}, f["projects/s42/_team.yml"]
    assert f["projects/_unowned/_team.yml"] == {} and f["projects/_cleanup/_team.yml"] == {}, "no team defaults in _ folders"
    # sof_code / service_id from the match (its suggested_binding is opt-in: no binding here); the existing sof-s1 tag is not repeated in tags
    assert f["projects/s42/org_one.yaml"] == {"key": "org:one", "name": "org:one", "sof_code": "S1", "service_id": "42", "tags": ["y"],
                                              "quality_gate": "strict-gate", "quality_profiles": {"java": "my-java"}}, f["projects/s42/org_one.yaml"]
    assert f["projects/s42/org_two.yaml"]["user_roles"] == {"ci": "scanner"}
    assert f["projects/_conflict/FOO_dup.yaml"]["service_id"] == "42", "a conflict keeps the values it has"
    assert {f["projects/_conflict/FOO_dup.yaml"]["key"], f["projects/_conflict/FOO_dup__2.yaml"]["key"]} == {"FOO:dup", "FOO_dup"}, "same file name: both kept"
    # public: implicit user/codeviewer on both sides, so the standard "Admins" grant is not repeated
    assert f["projects/_unowned/lonely.yaml"] == {"key": "lonely", "name": "lonely", "visibility": "public", "tags": ["x"],
                                                   "main_branch": "master"}, f["projects/_unowned/lonely.yaml"]
    assert f["config/conventions.yaml"]["standard_groups"] == {"Admins": "set-admin-user"}
    assert "config/alm/gh.yaml" not in f and sum("gh" in x or "gl" in x for x in conv.report["Not managed"]) == 2
    managed = Converter(snap, load_settings(None) | {"manage_alm": True})
    managed.run()
    g = {k: v[0] for k, v in managed.files.items()}
    assert g["config/alm/gh.yaml"] == {"url": "u", "app_id": "1", "client_id": "c"}, g["config/alm/gh.yaml"]
    assert g["projects/_unowned/lonely.yaml"]["binding"] == {"alm": "gh", "repository": "o/r", "monorepo": False}
    bound = Converter(snap, load_settings(None) | {"manage_alm": True, "add_matched_bindings": True}, props)
    bound.run()
    b = {k: v[0] for k, v in bound.files.items()}
    assert b["projects/s42/org_one.yaml"]["binding"] == {"alm": "gh", "repository": "org/one"}, b["projects/s42/org_one.yaml"]
    assert b["projects/_unowned/lonely.yaml"]["binding"]["repository"] == "o/r", "an existing binding is never replaced"
    no_alm = Converter(snap, load_settings(None) | {"add_matched_bindings": True}, props)
    no_alm.run()
    assert "binding" not in no_alm.files["projects/s42/org_one.yaml"][0] and no_alm.report["Bindings not added"], "needs manage_alm"
    try:  # an unreadable project would be missing from the data -> refuse
        Converter(snap | {"unreadable.json": ["org:hidden"]}, load_settings(None)).run()
        raise AssertionError("unreadable projects must stop the generation")
    except SystemExit:
        pass
    with tempfile.TemporaryDirectory() as tmp:
        write(conv, tfvars, Path(tmp), Path("environments/main"), Path(tmp, "r.md"), force=False)
        assert (Path(tmp) / "projects/s42/org_one.yaml").read_text().startswith(HEADER)
        assert "../../schemas/project.schema.json" in (Path(tmp) / "projects/s42/org_one.yaml").read_text()
        try:
            write(conv, tfvars, Path(tmp), Path("environments/main"), Path(tmp, "r.md"), force=False)
            raise AssertionError("second write without --force must refuse")
        except SystemExit:
            pass
    # names with '/' (provider splits association IDs on '/'), the template's creator grant, drifted permissions
    import copy
    snap2 = copy.deepcopy(snap)
    snap2["permissions.json"]["templates"][0]["permissions"] = [{"key": "admin", "withProjectCreator": True}]
    snap2["projects.json"] = [
        proj("slash:g", quality_gate={"name": "Team A/B", "default": False}, groups=[{"name": "Admins", "permissions": ["admin", "user"]}],
             quality_profiles=[{"language": "java", "name": "Java/Strict", "isDefault": False}]),
        proj("creator:p", groups=[{"name": "Admins", "permissions": ["admin", "user"]}], users=[{"login": "alice", "permissions": ["admin"]}]),
        proj("drift:p", groups=[{"name": "Admins", "permissions": ["user"]}]),
    ]
    keep = Converter(snap2, load_settings(None))
    keep.run()
    k = {path: v[0] for path, v in keep.files.items()}
    slash = k["projects/_unowned/slash_g.yaml"]
    assert "quality_gate" not in slash and "quality_profiles" not in slash, slash
    assert keep.needs_rename == {("quality_gate", "Team A/B", ""): ["slash:g"], ("quality_profile", "Java/Strict", "java"): ["slash:g"]}, keep.needs_rename
    assert "user_roles" not in k["projects/_unowned/creator_p.yaml"], "the template's creator grant is not pinned per project"
    assert "Admins" in k["projects/_unowned/drift_p.yaml"]["group_roles"] and keep.report["Permissions differ from the standard (kept)"], "default: drift kept"
    follow = Converter(snap2, load_settings(None) | {"follow_standard_permissions": True})
    follow.run()
    assert "group_roles" not in follow.files["projects/_unowned/drift_p.yaml"][0], "follow: the standard applies"
    assert follow.report["Permissions set to the standard"] == ["drift:p: Admins: user -> set-admin-user"], follow.report["Permissions set to the standard"]
    with tempfile.TemporaryDirectory() as tmp:
        write_needs_rename(keep, Path(tmp, "n.csv"))
        rows = Path(tmp, "n.csv").read_text(encoding="utf-8-sig").splitlines()
        assert rows[1:] == ["quality_gate,Team A/B,,Team A-B,1,slash:g", "quality_profile,Java/Strict,java,Java-Strict,1,slash:g"], rows
    print("self-test ok")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--snapshot", default=CONFIG["snapshot"], help="raw SonarQube data (default: %(default)s)")
    p.add_argument("--properties", default=CONFIG["properties"], help="project key => sof_code/service_id; skipped if missing (default: %(default)s)")
    p.add_argument("--out", default=CONFIG["out"], help="repository root for config/ and projects/ (default: %(default)s)")
    p.add_argument("--env-dir", default=CONFIG["env_dir"], help="root module dir, relative to --out (default: %(default)s)")
    p.add_argument("--settings", default=CONFIG["settings"], help="mapping settings (default: %(default)s)")
    p.add_argument("--report", default=CONFIG["report"], help="report file (default: %(default)s)")
    p.add_argument("--force", action="store_true", help="overwrite existing data files (never deletes any)")
    p.add_argument("--self-test", action="store_true", help="run built-in checks and exit")
    args = p.parse_args()
    if args.self_test:
        return self_test()

    snap = {f.name: json.loads(f.read_text()) for f in Path(args.snapshot).glob("*.json")}
    props_file = Path(args.properties)
    properties = json.loads(props_file.read_text()) if props_file.exists() else {}
    if not props_file.exists():
        print(f"note: {props_file} not found - no sof_code / service_id (run the GitHub fetch + transform steps first)")
    conv = Converter(snap, load_settings(args.settings), properties)
    tfvars = conv.run()
    out = Path(args.out)
    write(conv, tfvars, out, Path(args.env_dir), Path(args.report), args.force)
    n_projects = sum(1 for k in conv.files if k.startswith("projects/") and not k.endswith("_team.yml"))
    n_props = sum(1 for x in snap["projects.json"] if x["key"] in properties)
    print(f"wrote {len(conv.files)} files ({n_projects} projects, {n_props} with GitHub properties) "
          f"under {out}/ and {Path(args.env_dir) / 'terraform.auto.tfvars.json'}")
    for section, items in sorted(conv.report.items()):
        print(f"  {section}: {len(items)}")
    print(f"Read {args.report} before planning.")


if __name__ == "__main__":
    main()
