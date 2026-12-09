import json
from pathlib import Path

import pytest
from sonar_iac_bootstrap.generate.config.hcl import render
from sonar_iac_bootstrap.generate.config.model import Report
from sonar_iac_bootstrap.generate.config.onboarding import Onboarding
from sonar_iac_bootstrap.generate.config.run import Generated, Generator
from sonar_iac_bootstrap.generate.config.write import Writer, write_needs_rename
from sonar_iac_bootstrap.generate.imports import planned
from sonar_iac_bootstrap.lib.snapshot import Snapshot
from sonar_iac_bootstrap.settings import Settings
from sonar_iac_bootstrap.workspace import Workspace

from bootstrap.tests.fakes import generate, proj
from sonar_iac.common import Json
from sonar_iac.config import Config
from sonar_iac.repository import ProjectStore

ADMINS = [{"name": "Admins", "permissions": ["admin", "user"]}]


def test_platform_data(snap: Json, props: Json) -> None:
    conv, tfvars, _ = generate(snap, props)
    assert (tfvars["sonar_host"], tfvars["permission_template_name"]) == ("https://sq.internal:9000", "Default template"), tfvars
    assert tfvars["settings"] == {"sonar.a": "1", "sonar.core.serverBaseURL": "https://sq.acme.example", "sonar.auth.github.enabled": "true"}, \
        "SQ-12: MQR mode is API v2 only, reported; the instance's URL and auth with the other settings"
    assert tfvars["secured_setting_keys"] == ["sonar.x.secured"], tfvars
    assert not {"overlay", "plugins", "secured_settings"} & set(tfvars), "one variable per value, no secret values"
    assert any("sonar.multi-quality-mode.enabled" in x for x in conv.sections["Not managed"])
    assert tfvars["multi_settings"] == {"sonar.global.exclusions": ["**/gen/**"]}, "SQ-17"
    assert tfvars["standard_groups"] == {"Admins": "set-admin-user"} and tfvars["project_key_pattern"] == r"^[A-Za-z0-9_.:-]+$"
    assert tfvars["alm"] == {"gh": {"managed": False}}
    assert sum("integration gh" in x or "integration gl" in x for x in conv.sections["Not managed"]) == 2


def test_a_skipped_secured_setting_is_not_managed(snap: Json, props: Json) -> None:
    skipped, tfvars, _ = generate(snap, props, skip_settings=["sonar.x.secured"])
    assert "secured_setting_keys" not in tfvars, "a skipped secured setting is not managed"
    assert "secured setting sonar.x.secured: in skip_settings, stays as it is in SonarQube" in skipped.sections["Not managed"]


def test_gates_and_profiles(snap: Json, props: Json) -> None:
    conv, _, f = generate(snap, props)
    assert f["data/quality_profiles/java/my-java.yaml"] == {"name": "My Java", "language": "java", "parent": "Sonar way", "is_default": False,
                                                              "editors": {"groups": ["Java Leads"]}, "rules": {
        "activate": {"acme:custom": {}, "java:S2": {"severity": "BLOCKER"}, "java:S3": {"params": {"max": "9"}}, "java:S9": {}},
        "deactivate": ["java:S4"]}}, "SQ-68: inherited rules left out; severity / params only where not the default"
    assert "editors" not in f["data/quality_gates/strict-gate.yaml"]
    assert not any(k.startswith("config/rules/") for k in f)
    assert {"gate 'Strict Gate' editor group Leads - gates are code; remove it in the UI", "plugin acme - part of the server deployment",
            "custom rules - made in the UI; a profile activates them by key"} <= set(conv.sections["Not managed"]), conv.sections["Not managed"]


def test_manage_profile_rules_false_writes_no_rules_even_when_the_raw_data_has_them(snap: Json, props: Json) -> None:
    conv, tfvars, f = generate(snap, props, manage_profile_rules=False)
    assert "rules" not in f["data/quality_profiles/java/my-java.yaml"] and "rules" not in f["data/quality_profiles/java/my-child.yaml"]
    assert "rules of profile 'My Java' (java) - manage_profile_rules is false" in conv.sections["Not managed"]
    assert not [a for a, t, _ in planned(f, tfvars) if t.endswith(("_activate_rule", "_deactivate_rule"))], "no rule, so no rule import"


def test_project_folders(snap: Json, props: Json) -> None:
    _, _, f = generate(snap, props)
    projects = sorted(k for k in f if k.startswith("data/projects/") and not k.endswith("_team.yml"))
    assert projects == ["data/projects/_cleanup/org_never.yaml", "data/projects/_cleanup/org_old.yaml", "data/projects/_conflict/FOO_dup.yaml", "data/projects/_conflict/FOO_dup__2.yaml",
                        "data/projects/_unowned/lonely.yaml",
                        "data/projects/_unowned/org_nosvc.yaml", "data/projects/s42/org_one.yaml", "data/projects/s42/org_two.yaml"], projects
    assert f["data/projects/s42/_team.yml"] == {"tags": ["x"], "group_roles": {"Devs": "reader"}, "exclude_standard_groups": ["Admins"]}, f["data/projects/s42/_team.yml"]
    assert f["data/projects/_unowned/_team.yml"] == {} and f["data/projects/_cleanup/_team.yml"] == {}, "no team defaults in _ folders"
    assert f["data/projects/s42/org_one.yaml"] == {"key": "org:one", "name": "org:one", "sof_code": "S1", "service_id": "42", "tags": ["y"],
                                              "quality_gate": "strict-gate", "quality_profiles": {"java": "my-java"}}, f["data/projects/s42/org_one.yaml"]
    assert f["data/projects/_conflict/FOO_dup.yaml"]["service_id"] == "42", "a conflict keeps the values it has"
    assert {f["data/projects/_conflict/FOO_dup.yaml"]["key"], f["data/projects/_conflict/FOO_dup__2.yaml"]["key"]} == {"FOO:dup", "FOO_dup"}, "same file name: both kept"
    assert f["data/projects/_unowned/lonely.yaml"] == {"key": "lonely", "name": "lonely", "visibility": "public", "tags": ["x"],
                                                   "main_branch": "master", "binding": {"alm": "gh", "repository": "o/r", "monorepo": False}}, f["data/projects/_unowned/lonely.yaml"]


def test_project_values_and_what_is_not_managed(snap: Json, props: Json) -> None:
    conv, _, f = generate(snap, props)
    nm = conv.sections["Not managed"]
    assert f["data/projects/s42/org_two.yaml"]["user_roles"] == {"ci": "scanner"}, "SQ-12: an upper-case login is reported, not managed"
    assert any("user Bob.X" in x for x in nm)
    assert f["data/projects/_unowned/org_nosvc.yaml"]["links"] == {"Runbook": "https://r"}, "SQ-47: built-in link types are not managed"
    assert {"org:nosvc: link Homepage (built-in type, set by the scanner: sonar.links.*)",
            "org:nosvc: link SCM_dev (built-in type, set by the scanner: sonar.links.*)"} <= set(nm), nm
    for line in ("global permission: group sonar-admins (admin, gateadmin)", "global permission: user bob (provisioning)",
                 "global webhook 'ci' -> ci.acme.example (has a secret)", "org:two: webhook 'jira' -> jira.acme.example",
                 "org:two: branch release new code period NUMBER_OF_DAYS 30", "application app: branch rc"):
        assert line in nm, (line, nm)
    assert not any("pw" in x for x in nm), "webhook credentials never reach the report"
    two = f["data/projects/s42/org_two.yaml"]
    assert two["new_code_period"] == {"type": "NUMBER_OF_DAYS", "value": "14"}, two
    assert not any("branch main" in x for x in nm), nm
    assert two["multi_settings"] == {"sonar.exclusions": ["**/gen/**", "**/*.min.js"]}, two
    assert two["field_settings"] == {"sonar.issue.ignore.multicriteria": [{"ruleKey": "java:S1", "resourceKey": "**/old/**"}]}, two


def test_architectureadmin_in_the_template(snap: Json) -> None:
    snap["permissions.json"]["templates"][0]["groups"] = [{"name": "Admins", "permissions": ["admin", "architectureadmin", "user"]}]
    snap["projects.json"] = [proj("std:p", groups=ADMINS)]
    arch, arch_tfvars, files = generate(snap)
    assert "group_roles" not in files["data/projects/_unowned/std_p.yaml"] and "Permissions differ from the standard (kept)" not in arch.sections
    assert arch_tfvars["permission_sets"]["set-admin-user"] == ["admin", "user"]
    assert any("Admins architectureadmin" in x for x in arch.sections["Not managed"]), arch.sections["Not managed"]


def test_another_template_with_a_key_pattern_is_reported(snap: Json) -> None:
    snap["permissions.json"]["templates"].append({"id": "t2", "name": "Old", "projectKeyPattern": ".*", "groups": [], "users": []})
    old, _, _ = generate(snap)
    assert any("'Old' has projectKeyPattern .*" in x for x in old.sections["Check before the apply"]), old.sections


def test_manage_alm(snap: Json) -> None:
    _, tfvars, g = generate(snap, manage_alm=True)
    assert tfvars["alm"] == {"gh": {"url": "u", "app_id": "1", "client_id": "c"}}, "managed: with its details"
    assert g["data/projects/_unowned/lonely.yaml"]["binding"] == {"alm": "gh", "repository": "o/r", "monorepo": False}


def test_add_matched_bindings(snap: Json, props: Json) -> None:
    _, _, b = generate(snap, props, manage_alm=True, add_matched_bindings=True)
    assert b["data/projects/s42/org_one.yaml"]["binding"] == {"alm": "gh", "repository": "org/one"}, b["data/projects/s42/org_one.yaml"]
    assert b["data/projects/_unowned/lonely.yaml"]["binding"]["repository"] == "o/r", "an existing binding is never replaced"
    _, _, key_only = generate(snap, props, add_matched_bindings=True)
    assert key_only["data/projects/s42/org_one.yaml"]["binding"] == {"alm": "gh", "repository": "org/one"}, "key-only is enough"


def test_what_stops_the_generation(snap: Json) -> None:
    with pytest.raises(SystemExit):
        generate(snap | {"unreadable.json": ["org:hidden"]})
    with pytest.raises(SystemExit, match="org:one: HTTP 403"):
        generate(snap | {"unreadable_bindings.json": {"org:one": "HTTP 403"}})
    with pytest.raises(SystemExit, match="no default permission template"):
        generate(snap | {"permissions.json": snap["permissions.json"] | {"defaults": []}})


def test_write_hcl(snap: Json, props: Json, tmp_path: Path) -> None:
    report, tfvars, model = generate(snap, props)
    conv, cfg = Generated(model, tfvars, report), Config(root=tmp_path)
    Writer(cfg, Workspace.of(cfg)).write(conv, tmp_path / "r.md", force=False)
    read = lambda rel: (tmp_path / rel).read_text()
    base, host = json.loads(read("environments/base.tfvars.json")), json.loads(read("environments/prod/terraform.auto.tfvars.json"))
    assert host == {"sonar_host": "https://sq.internal:9000", "settings": {"sonar.core.serverBaseURL": "https://sq.acme.example"}}, "SQ-141: the host and URLs are prod's own"
    assert "sonar_host" not in base and "sonar.core.serverBaseURL" not in base["settings"] and base["settings"] | host["settings"] == tfvars["settings"], base
    assert not list(tmp_path.rglob("*.yaml")), "SQ-75: HCL only"
    gate = read("data/quality_gates/strict_gate.tf")
    assert gate.startswith('module "strict_gate" {\n  source = "../../modules/gate"\n  name   = "Strict Gate"\n'), gate
    assert "  conditions = {\n    coverage = {\n" in gate, "SQ-146: conditions keyed by metric"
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
    assert "_team.tf" not in {f.name for f in (tmp_path / "data/projects/_unowned").iterdir()}, "no team values in _ folders"
    assert {f.name for f in (tmp_path / "data/projects/_conflict").iterdir()} >= {"FOO_dup.tf", "FOO_dup__2.tf"}
    main = read("environments/prod/main.tf")
    teams = read("environments/prod/teams.tf")
    assert 'module "team_s42" {\n  source      = "../../data/projects/s42"\n  depends_on  = [module.platform]\n' in teams, teams
    assert "  projects = merge(module.team__cleanup.projects, module.team__conflict.projects, module.team__unowned.projects, module.team_s42.projects)" in teams
    assert "projects = local.view_projects" in main and "local.resolved" in read("environments/prod/outputs.tf"), "SQ-77: main.tf once, teams.tf kept by sonar-iac folders"
    assert '  projects   = [var.projects["org:one"]]' in read("data/applications/app.tf").splitlines() and "applications = module.applications.all" in main

    with pytest.raises(SystemExit, match="would overwrite"):
        Writer(cfg, Workspace.of(cfg)).write(conv, tmp_path / "r.md", force=False)
    (tmp_path / "data/projects/s42/gone.tf").write_text('module "gone" {\n  key = "gone"\n}\n')
    Writer(cfg, Workspace.of(cfg)).write(conv, tmp_path / "r.md", force=True)
    assert report.sections["Stale files (not written by this run - delete or keep by hand)"] == ["data/projects/s42/gone.tf"]
    assert (tmp_path / "data/projects/s42/gone.tf").exists() and "data/projects/s42/gone.tf" in read("r.md")


@pytest.fixture
def drift(snap: Json) -> Json:
    """A gate and a profile named with '/', the template's creator grant, and a project whose standard group differs."""
    snap["permissions.json"]["templates"][0]["permissions"] = [{"key": "admin", "withProjectCreator": True}]
    snap["projects.json"] = [
        proj("slash:g", quality_gate={"name": "Team A/B", "default": False}, groups=ADMINS,
             quality_profiles=[{"language": "java", "name": "Java/Strict", "isDefault": False}]),
        proj("creator:p", groups=ADMINS, users=[{"login": "alice", "permissions": ["admin"]}]),
        proj("drift:p", groups=[{"name": "Admins", "permissions": ["user"]}]),
    ]
    return snap


def test_names_with_a_slash_and_permission_drift(drift: Json, tmp_path: Path) -> None:
    keep, _, k = generate(drift)
    slash = k["data/projects/_unowned/slash_g.yaml"]
    assert "quality_gate" not in slash and "quality_profiles" not in slash, slash
    assert keep.needs_rename == {("quality_gate", "Team A/B", ""): ["slash:g"], ("quality_profile", "Java/Strict", "java"): ["slash:g"]}, keep.needs_rename
    assert "user_roles" not in k["data/projects/_unowned/creator_p.yaml"], "the template's creator grant is not pinned per project"
    assert "Admins" in k["data/projects/_unowned/drift_p.yaml"]["group_roles"] and keep.sections["Permissions differ from the standard (kept)"], "default: drift kept"
    write_needs_rename(keep, tmp_path / "n.csv")
    rows = (tmp_path / "n.csv").read_text(encoding="utf-8-sig").splitlines()
    assert rows[1:] == ["quality_gate,Team A/B,,Team A-B,1,slash:g", "quality_profile,Java/Strict,java,Java-Strict,1,slash:g"], rows


def test_follow_standard_permissions(drift: Json) -> None:
    follow, _, files = generate(drift, follow_standard_permissions=True)
    assert "group_roles" not in files["data/projects/_unowned/drift_p.yaml"], "follow: the standard applies"
    assert follow.sections["Permissions set to the standard"] == ["drift:p: Admins: user -> set-admin-user"], follow.sections["Permissions set to the standard"]


def test_slug_clashes(snap: Json) -> None:
    snap["quality_gates.json"] += [{"name": n, "conditions": [], "groups": [], "users": []} for n in ("team-a", "Team A")]
    snap["quality_profiles.json"] += [{"key": k, "name": n, "language": "java", "isBuiltIn": False, "isDefault": False}
                                      for k, n in (("p2", "Java strict"), ("p3", "Java (strict)"))]
    snap["projects.json"] = [proj("g:b", quality_gate={"name": "team-a", "default": False},
                                  quality_profiles=[{"language": "java", "name": "Java strict", "isDefault": False}])]
    clash, _, c = generate(snap)
    assert c["data/quality_gates/team-a.yaml"]["name"] == "Team A" and c["data/quality_gates/team-a-2.yaml"]["name"] == "team-a", sorted(c)
    assert c["data/quality_profiles/java/java-strict-2.yaml"]["name"] == "Java strict"
    assert "rules" not in c["data/quality_profiles/java/java-strict-2.yaml"], "no active rules in the raw data: no rules key"
    assert "rules of profile 'Java strict' (java) - the raw data has none: fetch again" in clash.sections["Not managed"]
    assert c["data/projects/_unowned/g_b.yaml"]["quality_gate"] == "team-a-2" and c["data/projects/_unowned/g_b.yaml"]["quality_profiles"] == {"java": "java-strict-2"}


def test_views(snap: Json) -> None:
    snap["applications.json"] = [{"key": "app", "name": "App", "projects": []}]
    snap["portfolios.json"] = [{"key": "pf", "name": "PF", "selectionMode": "NONE", "subViews": [
        {"key": "pf:app", "originalKey": "app", "name": "App", "qualifier": "APP"}, {"key": "pf-sub", "name": "Sub", "qualifier": "SVW"}]}]
    views, _, files = generate(snap)
    assert files["data/portfolios/pf.yaml"]["applications"] == ["app"], "SQ-64: an application in a portfolio is kept"
    pf = render(files)["data/portfolios/pf.tf"]
    assert 'applications   = [var.applications["app"]]' in pf and "selected" not in pf, pf
    assert "portfolio pf: sub-portfolio Sub" in views.sections["Not managed"] and not any("sub-portfolio App" in x for x in views.sections["Not managed"])


def test_a_grant_of_only_architectureadmin_is_no_grant(snap: Json) -> None:
    snap["permissions.json"]["templates"][0]["groups"].append({"name": "Archs", "permissions": ["architectureadmin"]})
    snap["projects.json"] = [proj("arch:p", groups=[*ADMINS, {"name": "Archs", "permissions": ["architectureadmin"]}],
                                  users=[{"login": "al", "permissions": ["architectureadmin"]}])]
    _, t6, files = generate(snap)
    a6 = files["data/projects/_unowned/arch_p.yaml"]
    assert "Archs" not in t6["standard_groups"] and not any(k == "set-" for k in t6["permission_sets"]), "SQ-66: no empty permission set"
    assert "group_roles" not in a6 and "user_roles" not in a6, ("SQ-66: a grant of only architectureadmin is no grant", a6)


def test_staged_onboarding(snap: Json, props: Json, tmp_path: Path) -> None:
    """SQ-83: the platform first, then a project, then its team, then FORCE."""
    root, cfg = tmp_path, Config(root=tmp_path)
    ws = Workspace.of(cfg)
    all_projects = lambda _: ProjectStore(cfg).all()

    def run(onboard: set[str] | None, force: bool = False) -> tuple[Report, Json, list[str]]:
        onboarding = Onboarding({p.key: (p.team, p.module) for p in all_projects(root / "data/projects")}, onboard, force)
        result = Generator(Snapshot(snap), Settings(), props, onboarding).run()
        Writer(cfg, ws).write(result, root / "r.md", force)
        w = json.loads(ws.written.read_text())
        model = json.loads(ws.model.read_text())
        return result.report, w, [a for a, _, _ in planned(model, json.loads((root / "environments/base.tfvars.json").read_text()), w)]

    c, w, addrs = run(set())
    assert not all_projects(root / "data/projects") and w["platform"] and (root / "data/quality_gates/strict_gate.tf").exists()
    assert not (root / "data/applications/app.tf").exists() and "application app: org:one" in c.sections["Views waiting for projects (onboard them, then generate again)"]
    assert "module.platform.sonarqube_permission_template.default" in addrs and not any(".team_" in a for a in addrs), addrs
    assert "s42: 2 project(s)" in c.sections["Not onboarded yet (ONBOARD=<folder or key> adds them)"], c.sections
    base = (root / "environments/base.tfvars.json").read_text()

    c, w, addrs = run({"org:one"})
    assert [p.key for p in all_projects(root / "data/projects")] == ["org:one"] and not (root / "data/projects/s42/_team.tf").exists()
    assert (root / "environments/base.tfvars.json").read_text() == base, "the platform data is kept"
    assert w["platform"] and {"data/applications/app.yaml", "data/projects/s42/org_one.yaml"} <= set(w["paths"]), ("the waiting view follows its project; earlier runs stay", w)
    assert "module.platform.sonarqube_permission_template.default" in addrs and "module.team_s42.module.org_one.sonarqube_project.this" in addrs
    assert "module.team_s42.module.org_one.sonarqube_project.this" in addrs
    (root / "data/projects/s42/org_one.tf").write_text((root / "data/projects/s42/org_one.tf").read_text().replace('"y"', '"y", "hand"'))

    c, w, addrs = run({"s42"})
    two = (root / "data/projects/s42/org_two.tf").read_text()
    assert "data/projects/s42/org_two.yaml" in w["paths"] and "data/projects/s42/org_one.yaml" in w["paths"] and "local.team" not in two and 'module "org_two"' in two, (w, two)
    assert "    Devs = \"reader\"" in two and '"hand"' in (root / "data/projects/s42/org_one.tf").read_text(), "joins with its own values; the file on disk is kept"
    assert {"module.team_s42.module.org_one", "module.team_s42.module.org_two"} <= {a.split(".sonarqube_")[0] for a in addrs}, addrs

    with pytest.raises(SystemExit, match="s99"):
        run({"s99"})

    c, w, addrs = run(None, force=True)
    assert (root / "data/projects/s42/_team.tf").exists() and "local.team.tags" in (root / "data/projects/s42/org_two.tf").read_text(), "FORCE factors the team"
    assert '"hand"' not in (root / "data/projects/s42/org_one.tf").read_text() and w["platform"]
    assert len(all_projects(root / "data/projects")) == len(snap["projects.json"]), "FORCE with no ONBOARD: everything"


def test_a_second_run_keeps_the_imports_of_the_first(snap: Json, props: Json, tmp_path: Path) -> None:
    """SQ-129: written.json and model.json add up over runs; the imports of `prod` (staged) and `test` (all) keep every object."""
    cfg = Config(root=tmp_path)
    ws = Workspace.of(cfg)

    def run(onboard: str | None, force: bool = False) -> tuple[set[str], set[str]]:
        onboarding = Onboarding.from_disk(ProjectStore(cfg), onboard, force)
        Writer(cfg, ws).write(Generator(Snapshot(snap), Settings(), props, onboarding).run(), tmp_path / "r.md", force)
        w, model = json.loads(ws.written.read_text()), json.loads(ws.model.read_text())
        tfvars = json.loads((tmp_path / "environments/base.tfvars.json").read_text())
        return ({a for a, _, _ in planned(model, tfvars, w)}, {a for a, _, _ in planned(model, tfvars)})

    first = run(None)
    assert any(".team_s42." in a for a in first[0])
    assert run(None) == first, "a rerun without --force records nothing less"

    run(None, force=True)
    full = run(None, force=True)
    for p in ProjectStore(cfg).all():
        (tmp_path / "data/projects" / p.team / f"{p.path.name}").unlink()
    ws.written.unlink()
    ws.model.unlink()
    run("none")
    run("org:one")
    main, test = run("org:two")
    assert {a for a in full[0] if "org_one" in a or "org_two" in a} <= main, "onboard one, then another: both stay"
    assert {a for a in full[1] if "org_one" in a or "org_two" in a} <= test


def test_a_reserved_name_is_renamed(snap: Json) -> None:
    snap["projects.json"] = [proj("moved"), proj("terraform")]
    _, _, f = generate(snap)
    files = {k for k in f if k.startswith("data/projects/_unowned/") and not k.endswith("_team.yml")}
    assert files == {"data/projects/_unowned/moved__2.yaml", "data/projects/_unowned/terraform__2.yaml"}, files
    assert not {k for k, v in render(f).items() if k.rsplit("/", 1)[-1] in ("moved.tf", "terraform.tf") and "module" in v}, "no object file takes a generated file's name"
