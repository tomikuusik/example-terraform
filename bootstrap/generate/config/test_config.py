import copy
import json
import tempfile
from pathlib import Path

from bootstrap.generate.config.context import Converter, load_settings
from bootstrap.generate.config.hcl import render
from bootstrap.generate.config.run import convert
from bootstrap.generate.config.write import WRITTEN, write, write_needs_rename
from bootstrap.generate.imports import planned
from tools.lib.common import Json
from tools.lib.projects import all_projects


def active(inherit: str = "NONE", severity: str = "MAJOR", params: dict[str, str] | None = None, default_severity: str = "MAJOR") -> Json:
    """One entry of a profile's active_rules, as the fetch saves it."""
    return {"inherit": inherit, "severity": severity, "params": params or {"max": "10", "fmt": "x"},
            "default_severity": default_severity, "default_params": {"max": "10", "fmt": "x"}}


def main() -> None:
    recent = "2026-11-01T10:00:00+0000"
    proj = lambda key, **kw: {"key": key, "name": key, "visibility": "private", "tags": [], "quality_gate": {"name": "Sonar way", "default": True},  # noqa: E731
                              "quality_profiles": [], "groups": [{"name": "Devs", "permissions": ["codeviewer", "user"]}], "users": [],
                              "settings": [], "links": [], "branches": [{"name": "main", "isMain": True}], "new_code_period": None,
                              "binding": None, "lastAnalysisDate": recent} | kw
    snap: Json = {
        "instance.json": {"host": "https://sq.internal:9000", "edition": "developer", "fetched_at": "2026-11-18T00:00:00+00:00",
                          "settings": [{"key": "sonar.core.id", "value": "x"}, {"key": "sonar.a", "value": "1"},
                                       {"key": "sonar.core.serverBaseURL", "value": "https://sq.acme.example"}, {"key": "sonar.auth.github.enabled", "value": "true"},
                                       {"key": "sonar.global.exclusions", "values": ["**/gen/**"]},
                                       {"key": "sonar.multi-quality-mode.enabled", "value": "true"}],
                          "secured_set": ["sonar.x.secured"], "new_code_period": {"type": "PREVIOUS_VERSION"}, "plugins": [{"key": "acme"}],
                          "webhooks": [{"name": "ci", "url": "https://u:pw@ci.acme.example/hook?t=x", "hasSecret": True}]},
        "permissions.json": {"defaults": [{"qualifier": "TRK", "templateId": "t1"}], "templates": [
            {"id": "t1", "name": "Default template", "groups": [{"name": "Admins", "permissions": ["admin", "user"]}], "users": []}],
            "global": {"groups": [{"name": "sonar-admins", "permissions": ["admin", "gateadmin"]}], "users": [{"login": "bob", "permissions": ["provisioning"]}]}},
        "quality_gates.json": [{"name": "Sonar way", "isBuiltIn": True, "conditions": []},
                               {"name": "Strict Gate", "isDefault": False, "conditions": [{"metric": "coverage", "op": "LT", "error": "80"}], "groups": [{"name": "Leads"}], "users": []}],
        "quality_profiles.json": [
            {"key": "p0", "name": "Sonar way", "language": "java", "isBuiltIn": True, "isDefault": True,
             "active_rules": {r: active() for r in ("java:S1", "java:S2", "java:S3", "java:S4")}},
            {"key": "p1", "name": "My Java", "language": "java", "isBuiltIn": False, "isDefault": False, "parentKey": "p0", "parentName": "Sonar way",
             "groups": [{"name": "Java Leads"}], "active_rules": {
                 "java:S1": active("INHERITED"),
                 "java:S2": active("OVERRIDES", severity="BLOCKER"),
                 "java:S3": active("OVERRIDES", params={"max": "9", "fmt": "x"}),
                 "java:S9": active(),
                 "acme:custom": active(severity="MINOR", default_severity="MINOR")}},
            {"key": "p4", "name": "My Child", "language": "java", "isBuiltIn": False, "isDefault": False, "parentKey": "p1", "parentName": "My Java"}],
        "applications.json": [{"key": "app", "name": "App", "projects": [{"key": "org:one"}], "branches": [{"name": "main", "isMain": True}, {"name": "rc", "isMain": False}]}],
        "alm.json": {"github": [{"key": "gh", "url": "u", "appId": "1", "clientId": "c"}], "gitlab": [{"key": "gl"}]},
        "projects.json": [
            proj("org:one", quality_gate={"name": "Strict Gate", "default": False}, tags=["x", "y", "sof-s1"],
                 quality_profiles=[{"language": "java", "name": "My Java", "isDefault": False}]),
            proj("org:two", tags=["x"], users=[{"login": "ci", "permissions": ["scan", "user", "codeviewer"]}, {"login": "Bob.X", "permissions": ["user"]}],
                 settings=[{"key": "sonar.exclusions", "values": ["**/gen/**", "**/*.min.js"]},
                           {"key": "sonar.issue.ignore.multicriteria", "fieldValues": [{"ruleKey": "java:S1", "resourceKey": "**/old/**"}]}],
                 webhooks=[{"name": "jira", "url": "https://jira.acme.example/x"}],
                 branch_new_code_periods=[{"projectKey": "org:two", "branchKey": "release", "type": "NUMBER_OF_DAYS", "value": "30"},
                                          {"projectKey": "org:two", "branchKey": "main", "type": "NUMBER_OF_DAYS", "value": "14"}]),
            proj("org:old", lastAnalysisDate="2025-01-01T00:00:00+0000"),
            proj("org:never", lastAnalysisDate=None),
            proj("org:nosvc", tags=["x"], links=[{"name": "Homepage", "type": "homepage", "url": "https://h"}, {"name": "SCM_dev", "type": "scm_dev", "url": "https://s"},
                                                 {"name": "Runbook", "type": "custom", "url": "https://r"}]),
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
    tfvars = convert(conv)
    f = {k: v[0] for k, v in conv.files.items()}
    assert (tfvars["sonar_host"], tfvars["permission_template_name"]) == ("https://sq.internal:9000", "Default template"), tfvars
    assert tfvars["settings"] == {"sonar.a": "1", "sonar.core.serverBaseURL": "https://sq.acme.example", "sonar.auth.github.enabled": "true"}, \
        "SQ-12: MQR mode is API v2 only, reported; the instance's URL and auth with the other settings"
    assert tfvars["secured_setting_keys"] == ["sonar.x.secured"], tfvars
    assert not {"overlay", "plugins", "secured_settings"} & set(tfvars), "one variable per value, no secret values"
    skipped = Converter(snap, load_settings(None) | {"skip_settings": ["sonar.x.secured"]}, props)
    assert "secured_setting_keys" not in convert(skipped), "a skipped secured setting is not managed"
    assert "secured setting sonar.x.secured: in skip_settings, stays as it is in SonarQube" in skipped.report["Not managed"]
    assert any("sonar.multi-quality-mode.enabled" in x for x in conv.report["Not managed"])
    assert tfvars["multi_settings"] == {"sonar.global.exclusions": ["**/gen/**"]}, "SQ-17"
    assert f["data/quality_profiles/java/my-java.yaml"] == {"name": "My Java", "language": "java", "parent": "Sonar way", "is_default": False,
                                                              "editors": {"groups": ["Java Leads"]}, "rules": {
        "activate": {"acme:custom": {}, "java:S2": {"severity": "BLOCKER"}, "java:S3": {"params": {"max": "9"}}, "java:S9": {}},
        "deactivate": ["java:S4"]}}, "SQ-68: inherited rules left out; severity / params only where not the default"
    assert "editors" not in f["data/quality_gates/strict-gate.yaml"]
    assert not any(k.startswith("config/rules/") for k in f)
    assert {"gate 'Strict Gate' editor group Leads - gates are code; remove it in the UI", "plugin acme - part of the server deployment",
            "custom rules - made in the UI; a profile activates them by key"} <= set(conv.report["Not managed"]), conv.report["Not managed"]
    projects = sorted(k for k in f if k.startswith("data/projects/") and not k.endswith("_team.yml"))
    assert projects == ["data/projects/_cleanup/org_never.yaml", "data/projects/_cleanup/org_old.yaml", "data/projects/_conflict/FOO_dup.yaml", "data/projects/_conflict/FOO_dup__2.yaml",
                        "data/projects/_unowned/lonely.yaml",
                        "data/projects/_unowned/org_nosvc.yaml", "data/projects/s42/org_one.yaml", "data/projects/s42/org_two.yaml"], projects
    assert f["data/projects/s42/_team.yml"] == {"tags": ["x"], "group_roles": {"Devs": "reader"}, "exclude_standard_groups": ["Admins"]}, f["data/projects/s42/_team.yml"]
    assert f["data/projects/_unowned/_team.yml"] == {} and f["data/projects/_cleanup/_team.yml"] == {}, "no team defaults in _ folders"
    assert f["data/projects/s42/org_one.yaml"] == {"key": "org:one", "name": "org:one", "sof_code": "S1", "service_id": "42", "tags": ["y"],
                                              "quality_gate": "strict-gate", "quality_profiles": {"java": "my-java"}}, f["data/projects/s42/org_one.yaml"]
    assert f["data/projects/s42/org_two.yaml"]["user_roles"] == {"ci": "scanner"}, "SQ-12: an upper-case login is reported, not managed"
    assert any("user Bob.X" in x for x in conv.report["Not managed"])
    assert f["data/projects/_conflict/FOO_dup.yaml"]["service_id"] == "42", "a conflict keeps the values it has"
    assert {f["data/projects/_conflict/FOO_dup.yaml"]["key"], f["data/projects/_conflict/FOO_dup__2.yaml"]["key"]} == {"FOO:dup", "FOO_dup"}, "same file name: both kept"
    assert f["data/projects/_unowned/lonely.yaml"] == {"key": "lonely", "name": "lonely", "visibility": "public", "tags": ["x"],
                                                   "main_branch": "master", "binding": {"alm": "gh", "repository": "o/r", "monorepo": False}}, f["data/projects/_unowned/lonely.yaml"]
    assert tfvars["standard_groups"] == {"Admins": "set-admin-user"} and tfvars["project_key_pattern"] == r"^[A-Za-z0-9_.:-]+$"
    nm = conv.report["Not managed"]
    assert f["data/projects/_unowned/org_nosvc.yaml"]["links"] == {"Runbook": "https://r"}, "SQ-47: built-in link types are not managed"
    assert {"org:nosvc: link Homepage (built-in type, set by the scanner: sonar.links.*)",
            "org:nosvc: link SCM_dev (built-in type, set by the scanner: sonar.links.*)"} <= set(nm), nm
    for line in ("global permission: group sonar-admins (admin, gateadmin)", "global permission: user bob (provisioning)",
                 "global webhook 'ci' -> ci.acme.example (has a secret)", "org:two: webhook 'jira' -> jira.acme.example",
                 "org:two: branch release new code period NUMBER_OF_DAYS 30", "application app: branch rc"):
        assert line in nm, (line, nm)
    assert not any("pw" in x for x in nm), "webhook credentials never reach the report"
    assert f["data/projects/s42/org_two.yaml"]["new_code_period"] == {"type": "NUMBER_OF_DAYS", "value": "14"}, f["data/projects/s42/org_two.yaml"]
    assert not any("branch main" in x for x in nm), nm
    two = f["data/projects/s42/org_two.yaml"]
    assert two["multi_settings"] == {"sonar.exclusions": ["**/gen/**", "**/*.min.js"]}, two
    assert two["field_settings"] == {"sonar.issue.ignore.multicriteria": [{"ruleKey": "java:S1", "resourceKey": "**/old/**"}]}, two
    snap4 = copy.deepcopy(snap)
    snap4["permissions.json"]["templates"][0]["groups"] = [{"name": "Admins", "permissions": ["admin", "architectureadmin", "user"]}]
    snap4["projects.json"] = [proj("std:p", groups=[{"name": "Admins", "permissions": ["admin", "user"]}])]
    arch = Converter(snap4, load_settings(None))
    arch_tfvars = convert(arch)
    assert "group_roles" not in arch.files["data/projects/_unowned/std_p.yaml"][0] and "Permissions differ from the standard (kept)" not in arch.report
    assert arch_tfvars["permission_sets"]["set-admin-user"] == ["admin", "user"]
    assert any("Admins architectureadmin" in x for x in arch.report["Not managed"]), arch.report["Not managed"]
    snap4["permissions.json"]["templates"].append({"id": "t2", "name": "Old", "projectKeyPattern": ".*", "groups": [], "users": []})
    old = Converter(snap4, load_settings(None))
    convert(old)
    assert any("'Old' has projectKeyPattern .*" in x for x in old.report["Check before the apply"]), old.report
    assert tfvars["alm"] == {"gh": {"managed": False}}
    assert sum("integration gh" in x or "integration gl" in x for x in conv.report["Not managed"]) == 2
    managed = Converter(snap, load_settings(None) | {"manage_alm": True})
    assert convert(managed)["alm"] == {"gh": {"url": "u", "app_id": "1", "client_id": "c"}}, "managed: with its details"
    g = {k: v[0] for k, v in managed.files.items()}
    assert g["data/projects/_unowned/lonely.yaml"]["binding"] == {"alm": "gh", "repository": "o/r", "monorepo": False}
    bound = Converter(snap, load_settings(None) | {"manage_alm": True, "add_matched_bindings": True}, props)
    convert(bound)
    b = {k: v[0] for k, v in bound.files.items()}
    assert b["data/projects/s42/org_one.yaml"]["binding"] == {"alm": "gh", "repository": "org/one"}, b["data/projects/s42/org_one.yaml"]
    assert b["data/projects/_unowned/lonely.yaml"]["binding"]["repository"] == "o/r", "an existing binding is never replaced"
    key_only = Converter(snap, load_settings(None) | {"add_matched_bindings": True}, props)
    convert(key_only)
    assert key_only.files["data/projects/s42/org_one.yaml"][0]["binding"] == {"alm": "gh", "repository": "org/one"}, "key-only is enough"
    try:
        convert(Converter(snap | {"unreadable.json": ["org:hidden"]}, load_settings(None)))
        raise AssertionError("unreadable projects must stop the generation")
    except SystemExit:
        pass
    try:
        convert(Converter(snap | {"unreadable_bindings.json": {"org:one": "HTTP 403"}}, load_settings(None)))
        raise AssertionError("unreadable bindings must stop the generation")
    except SystemExit as e:
        assert "org:one: HTTP 403" in str(e.code), e.code
    with tempfile.TemporaryDirectory() as tmp:
        write(conv, tfvars, Path(tmp), Path("environments/main"), Path(tmp, "r.md"), force=False)
        read = lambda rel: Path(tmp, rel).read_text()  # noqa: E731
        assert json.loads(read("environments/base.tfvars.json")) == tfvars, "the platform data: all of it in the base"
        assert not list(Path(tmp).rglob("*.yaml")), "SQ-75: HCL only"
        gate = read("data/quality_gates/strict_gate.tf")
        assert gate.startswith('module "strict_gate" {\n  source = "../../modules/gate"\n  name   = "Strict Gate"\n'), gate
        assert "module.strict_gate" in read("data/quality_gates/outputs.tf")
        assert 'parent   = "Sonar way"' in read("data/quality_profiles/java_my_java.tf"), "a built-in parent stays a name"
        assert "parent   = module.java_my_java.name" in read("data/quality_profiles/java_my_child.tf"), "SQ-75: a managed parent is a reference"
        assert read("data/projects/s42/_team.tf").endswith('locals {\n  team = {\n    group_roles = {\n      Devs = "reader"\n    }\n'
                                                           '    tags                    = ["x"]\n    exclude_standard_groups = ["Admins"]\n  }\n}\n')
        one = read("data/projects/s42/org_one.tf")
        for line in ('  source       = "../../../modules/project"', "  quality_gate = var.gates.strict_gate.name", '    java = var.profiles.java_my_java.name',
                     '  tags                    = concat(local.team.tags, ["y", "sof-S1", "service-42"])',
                     "  group_roles             = local.team.group_roles", "  conventions  = var.conventions"):
            assert line in one.splitlines(), (line, one)
        assert 'module "org_one"' in one and "visibility" not in one, "only what the project sets"
        assert '"org:one" = module.org_one.key' in read("data/projects/s42/outputs.tf")
        assert "_team.tf" not in {f.name for f in Path(tmp, "data/projects/_unowned").iterdir()}, "no team values in _ folders"
        assert {f.name for f in Path(tmp, "data/projects/_conflict").iterdir()} >= {"FOO_dup.tf", "FOO_dup__2.tf"}
        main = read("environments/main/main.tf")
        teams = read("environments/main/teams.tf")
        assert 'module "team_s42" {\n  source      = "../../data/projects/s42"\n  depends_on  = [module.platform]\n' in teams, teams
        assert "  projects = merge(module.team__cleanup.projects, module.team__conflict.projects, module.team__unowned.projects, module.team_s42.projects)" in teams
        assert "projects = local.projects" in main and "local.resolved" in read("environments/main/outputs.tf"), "SQ-77: main.tf once, teams.tf kept by tools/folders.py"
        assert '  projects   = [var.projects["org:one"]]' in read("data/applications/app.tf").splitlines() and "applications = module.applications.all" in main
        try:
            write(conv, tfvars, Path(tmp), Path("environments/main"), Path(tmp, "r.md"), force=False)
            raise AssertionError("a project file on disk is never overwritten without --force")
        except SystemExit as e:
            assert "would overwrite" in str(e.code), e.code
        (Path(tmp) / "data/projects/s42/gone.tf").write_text('module "gone" {\n  key = "gone"\n}\n')
        write(conv, tfvars, Path(tmp), Path("environments/main"), Path(tmp, "r.md"), force=True)
        assert conv.report["Stale files (not written by this run - delete or keep by hand)"] == ["data/projects/s42/gone.tf"]
        assert (Path(tmp) / "data/projects/s42/gone.tf").exists() and "data/projects/s42/gone.tf" in read("r.md")
    snap2 = copy.deepcopy(snap)
    snap2["permissions.json"]["templates"][0]["permissions"] = [{"key": "admin", "withProjectCreator": True}]
    snap2["projects.json"] = [
        proj("slash:g", quality_gate={"name": "Team A/B", "default": False}, groups=[{"name": "Admins", "permissions": ["admin", "user"]}],
             quality_profiles=[{"language": "java", "name": "Java/Strict", "isDefault": False}]),
        proj("creator:p", groups=[{"name": "Admins", "permissions": ["admin", "user"]}], users=[{"login": "alice", "permissions": ["admin"]}]),
        proj("drift:p", groups=[{"name": "Admins", "permissions": ["user"]}]),
    ]
    keep = Converter(snap2, load_settings(None))
    convert(keep)
    k = {path: v[0] for path, v in keep.files.items()}
    slash = k["data/projects/_unowned/slash_g.yaml"]
    assert "quality_gate" not in slash and "quality_profiles" not in slash, slash
    assert keep.needs_rename == {("quality_gate", "Team A/B", ""): ["slash:g"], ("quality_profile", "Java/Strict", "java"): ["slash:g"]}, keep.needs_rename
    assert "user_roles" not in k["data/projects/_unowned/creator_p.yaml"], "the template's creator grant is not pinned per project"
    assert "Admins" in k["data/projects/_unowned/drift_p.yaml"]["group_roles"] and keep.report["Permissions differ from the standard (kept)"], "default: drift kept"
    follow = Converter(snap2, load_settings(None) | {"follow_standard_permissions": True})
    convert(follow)
    assert "group_roles" not in follow.files["data/projects/_unowned/drift_p.yaml"][0], "follow: the standard applies"
    assert follow.report["Permissions set to the standard"] == ["drift:p: Admins: user -> set-admin-user"], follow.report["Permissions set to the standard"]
    snap3 = copy.deepcopy(snap)
    snap3["quality_gates.json"] += [{"name": n, "conditions": [], "groups": [], "users": []} for n in ("team-a", "Team A")]
    snap3["quality_profiles.json"] += [{"key": k, "name": n, "language": "java", "isBuiltIn": False, "isDefault": False}
                                       for k, n in (("p2", "Java strict"), ("p3", "Java (strict)"))]
    snap3["projects.json"] = [proj("g:b", quality_gate={"name": "team-a", "default": False},
                                   quality_profiles=[{"language": "java", "name": "Java strict", "isDefault": False}])]
    clash = Converter(snap3, load_settings(None))
    convert(clash)
    c = {path: v[0] for path, v in clash.files.items()}
    assert c["data/quality_gates/team-a.yaml"]["name"] == "Team A" and c["data/quality_gates/team-a-2.yaml"]["name"] == "team-a", sorted(c)
    assert c["data/quality_profiles/java/java-strict-2.yaml"]["name"] == "Java strict"
    assert "rules" not in c["data/quality_profiles/java/java-strict-2.yaml"], "no active rules in the raw data: no rules key"
    assert "rules of profile 'Java strict' (java) - the raw data has none: fetch again" in clash.report["Not managed"]
    assert c["data/projects/_unowned/g_b.yaml"]["quality_gate"] == "team-a-2" and c["data/projects/_unowned/g_b.yaml"]["quality_profiles"] == {"java": "java-strict-2"}
    with tempfile.TemporaryDirectory() as tmp:
        write_needs_rename(keep, Path(tmp, "n.csv"))
        rows = Path(tmp, "n.csv").read_text(encoding="utf-8-sig").splitlines()
        assert rows[1:] == ["quality_gate,Team A/B,,Team A-B,1,slash:g", "quality_profile,Java/Strict,java,Java-Strict,1,slash:g"], rows
    snap5 = copy.deepcopy(snap)
    snap5["applications.json"] = [{"key": "app", "name": "App", "projects": []}]
    snap5["portfolios.json"] = [{"key": "pf", "name": "PF", "selectionMode": "NONE", "subViews": [
        {"key": "pf:app", "originalKey": "app", "name": "App", "qualifier": "APP"}, {"key": "pf-sub", "name": "Sub", "qualifier": "SVW"}]}]
    views = Converter(snap5, load_settings(None))
    convert(views)
    assert views.files["data/portfolios/pf.yaml"][0]["applications"] == ["app"], "SQ-64: an application in a portfolio is kept"
    pf = render({k: v[0] for k, v in views.files.items()}, "environments/main")["data/portfolios/pf.tf"]
    assert 'applications   = [var.applications["app"]]' in pf and "selected" not in pf, pf
    assert "portfolio pf: sub-portfolio Sub" in views.report["Not managed"] and not any("sub-portfolio App" in x for x in views.report["Not managed"])
    snap6 = copy.deepcopy(snap)
    snap6["permissions.json"]["templates"][0]["groups"].append({"name": "Archs", "permissions": ["architectureadmin"]})
    snap6["projects.json"] = [proj("arch:p", groups=[{"name": "Admins", "permissions": ["admin", "user"]}, {"name": "Archs", "permissions": ["architectureadmin"]}],
                                   users=[{"login": "al", "permissions": ["architectureadmin"]}])]
    unlisted = Converter(snap6, load_settings(None))
    t6 = convert(unlisted)
    a6 = unlisted.files["data/projects/_unowned/arch_p.yaml"][0]
    assert "Archs" not in t6["standard_groups"] and not any(k == "set-" for k in t6["permission_sets"]), "SQ-66: no empty permission set"
    assert "group_roles" not in a6 and "user_roles" not in a6, ("SQ-66: a grant of only architectureadmin is no grant", a6)
    staged(snap, props)
    try:
        convert(Converter(snap | {"permissions.json": snap["permissions.json"] | {"defaults": []}}, load_settings(None)))
        raise AssertionError("no default template must stop the generation")
    except SystemExit as e:
        assert "no default permission template" in str(e.code), e.code


def staged(snap: Json, props: Json) -> None:
    """SQ-83: the platform first, then a project, then its team, then FORCE."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)

        def run(onboard: set[str] | None, force: bool = False) -> tuple[Converter, Json, list[str]]:
            c = Converter(snap, load_settings(None), props)
            c.onboarded = {p.key: (p.team, p.module) for p in all_projects(root / "data/projects")}
            c.onboard, c.force = onboard, force
            write(c, convert(c), root, Path("environments/main"), root / "r.md", force)
            w = json.loads((root / WRITTEN).read_text())
            model = json.loads((root / ".bootstrap/derived/model.json").read_text())
            return c, w, [a for a, _, _ in planned(model, json.loads((root / "environments/base.tfvars.json").read_text()), w)]

        c, w, addrs = run(set())
        assert not all_projects(root / "data/projects") and w["platform"] and (root / "data/quality_gates/strict_gate.tf").exists()
        assert not (root / "data/applications/app.tf").exists() and "application app: org:one" in c.report["Views waiting for projects (onboard them, then generate again)"]
        assert "module.platform.sonarqube_permission_template.default" in addrs and not any(".team_" in a for a in addrs), addrs
        assert "s42: 2 project(s)" in c.report["Not onboarded yet (ONBOARD=<folder or key> adds them)"], c.report
        base = (root / "environments/base.tfvars.json").read_text()
        c, w, addrs = run({"org:one"})
        assert [p.key for p in all_projects(root / "data/projects")] == ["org:one"] and not (root / "data/projects/s42/_team.tf").exists()
        assert not w["platform"] and (root / "environments/base.tfvars.json").read_text() == base, "the platform data is kept"
        assert w["paths"] == ["data/applications/app.yaml", "data/projects/s42/org_one.yaml"], ("the waiting view follows its project", w)
        assert not any(a.startswith("module.platform.") or a.startswith("module.gates.") for a in addrs), addrs
        assert "module.team_s42.module.org_one.sonarqube_project.this" in addrs
        (root / "data/projects/s42/org_one.tf").write_text((root / "data/projects/s42/org_one.tf").read_text().replace('"y"', '"y", "hand"'))
        c, w, addrs = run({"s42"})
        two = (root / "data/projects/s42/org_two.tf").read_text()
        assert w["paths"] == ["data/projects/s42/org_two.yaml"] and "local.team" not in two and 'module "org_two"' in two, (w, two)
        assert "    Devs = \"reader\"" in two and '"hand"' in (root / "data/projects/s42/org_one.tf").read_text(), "joins with its own values; the file on disk is kept"
        assert {a.split(".sonarqube_")[0] for a in addrs} == {"module.team_s42.module.org_two"}, addrs
        try:
            run({"s99"})
            raise AssertionError("an unknown folder or key must stop the run")
        except SystemExit as e:
            assert "s99" in str(e.code), e.code
        c, w, addrs = run(None, force=True)
        assert (root / "data/projects/s42/_team.tf").exists() and "local.team.tags" in (root / "data/projects/s42/org_two.tf").read_text(), "FORCE factors the team"
        assert '"hand"' not in (root / "data/projects/s42/org_one.tf").read_text() and w["platform"]
        assert len(all_projects(root / "data/projects")) == len(snap["projects.json"]), "FORCE with no ONBOARD: everything"


if __name__ == "__main__":
    main()
