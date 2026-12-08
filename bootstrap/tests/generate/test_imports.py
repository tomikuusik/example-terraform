import json
from pathlib import Path

import pytest
from sonar_iac_bootstrap import cli
from sonar_iac_bootstrap.generate.config.run import Generated
from sonar_iac_bootstrap.generate.config.write import Writer
from sonar_iac_bootstrap.generate.imports import (
    classify,
    only_creates,
    planned,
    project_address,
    render,
)
from sonar_iac_bootstrap.lib.snapshot import Snapshot
from sonar_iac_bootstrap.workspace import Workspace

from bootstrap.tests import fakes
from bootstrap.tests.fakes import generate
from sonar_iac.common import Json
from sonar_iac.config import Config

PROJECT = project_address("s1", "{}")
SNAP = Snapshot({
    "projects.json": [{"key": "A:x", "quality_gate": {"name": "Gate G", "default": False}, "quality_profiles": [{"name": "P", "language": "java"}],
                       "links": [{"id": "L1", "name": "Docs"}], "branches": [{"name": "main"}], "binding": None}],
    "quality_gates.json": [{"name": "Gate G"}], "quality_profiles.json": [{"name": "P", "language": "java", "key": "PK"}],
    "permissions.json": {"templates": [{"name": "T", "id": "T1"}]},
    "instance.json": {"settings": [{"key": "sonar.a"}], "secured_set": []}, "alm.json": {"github": [{"key": "gh"}]},
})
MODEL: dict[str, Json] = {  # path => data, as generate.config writes .bootstrap/derived/model.json
    "data/quality_gates/g.yaml": {"name": "Gate G", "editors": {"groups": ["Leads"]}},
    "data/quality_profiles/java/p.yaml": {"name": "P", "language": "java", "rules": {"activate": {"java:S1": {}}, "deactivate": ["java:S2"]}},
    "data/projects/s1/_team.yml": {"quality_gate": "g", "user_roles": {"ci": "dev"}},
    "data/projects/s1/A_x.yaml": {"key": "A:x", "name": "X", "quality_profiles": {"java": "p"}, "links": {"Docs": "https://x.acme.example"},
                             "main_branch": "main", "exclude_standard_groups": ["Ops"],
                             "binding": {"alm": "gh", "repository": "acme/x"}},
    "data/projects/s1/A_new.yaml": {"key": "A:new", "name": "New"},
    "data/projects/s1/A_null.yaml": {"key": "A:null", "name": "Null", "quality_gate": None},
    "data/projects/s1/A_pub.yaml": {"key": "A:pub", "name": "Pub", "visibility": "public", "user_roles": {"bob": "view"}},
    "data/applications/app.yaml": {"name": "App", "projects": ["A:x"]},
}
TFVARS: Json = {"permission_template_name": "T",
          "permission_sets": {"dev": ["user", "scan"], "view": ["codeviewer", "user"]}, "standard_groups": {"Devs": "dev", "Ops": "dev"},
          "settings": {"sonar.a": "1", "sonar.core.serverBaseURL": "https://x"}, "multi_settings": {"sonar.m": ["a"]},
          "secured_setting_keys": ["sonar.s.secured"],
          "alm": {"gh": {"url": "u", "app_id": "1", "client_id": "c"}, "gk": {"managed": False}}}
X = PROJECT.format("a_x") + "."


def test_planned_addresses() -> None:
    addrs = {a for a, _, _ in planned(MODEL, TFVARS)}
    x = X
    assert f"{x}sonarqube_permissions.groups[\"Devs\"]" in addrs and f"{x}sonarqube_permissions.groups[\"Ops\"]" not in addrs, "standard groups minus excluded"
    assert f"{x}sonarqube_permissions.users[\"ci\"]" in addrs, "team layer applies"
    assert "module.gates.module.g.sonarqube_qualitygate.this" in addrs, "SQ-76: a gate in its module of data/quality_gates"
    assert "module.applications.module.app.sonarqube_application.this" in addrs, "SQ-76: an application in data/applications"
    assert PROJECT.format("a_null") + ".sonarqube_qualitygate_project_association.this[0]" not in addrs, "project null unsets the team gate"
    pub = PROJECT.format("a_pub") + ".sonarqube_permissions."
    assert pub + 'users["bob"]' not in addrs and pub + 'users["ci"]' in addrs, "public: a grant of only implicit permissions is left out"
    assert PROJECT.format("a_new") + ".sonarqube_qualitygate_project_association.this[0]" in addrs
    assert f"{x}sonarqube_github_binding.this[0]" in addrs, "no edition gating: a binding in the files is planned"
    assert not any(t in a for a in addrs for t in ("usergroup_association.this[\"g|", "sonarqube_rule.", "sonarqube_plugin")), "SQ-21: not managed"
    assert not any('alm_github.this["gk"]' in a for a in addrs), "SQ-52: a key-only integration is never created"
    P = "module.platform."
    assert {P + 'sonarqube_setting.this["sonar.a"]', P + 'sonarqube_setting.this["sonar.core.serverBaseURL"]',
            P + 'sonarqube_secured_setting.this["sonar.s.secured"]'} <= addrs, "settings and secured settings from the tfvars"


def test_classify() -> None:
    r = classify(planned(MODEL, TFVARS), SNAP)
    x = X
    imported = dict(r["import"])
    assert imported[f"{x}sonarqube_project.this"] == "A:x?retrieve_badge_token=false"
    assert imported[f"{x}sonarqube_qualitygate_project_association.this[0]"] == "Gate G/A:x", "gate by name, from the team layer"
    assert imported[f"{x}sonarqube_qualityprofile_project_association.this[\"java\"]"] == "P/A:x/java"
    assert imported[f"{x}sonarqube_project_links.this[\"Docs\"]"] == "L1/A:x"
    assert imported["module.profiles.module.java_p.sonarqube_qualityprofile.this"] == "PK"
    assert imported["module.platform.sonarqube_permission_template.default"] == "T1"
    assert 'module.platform.sonarqube_setting.this["sonar.a"]' in r["idempotent"], "setting imports fail on 26.11: created instead"
    assert 'module.platform.sonarqube_setting.multi["sonar.m"]' in r["new"], "SQ-17: multi-value instance settings have their own address"
    new = set(r["new"])
    assert PROJECT.format("a_new") + ".sonarqube_project.this" in new and f"{x}sonarqube_github_binding.this[0]" in new, r["new"]
    assert r["conflict"] == ['module.platform.sonarqube_alm_github.this["gh"]'], r["conflict"]
    assert f"{x}sonarqube_permissions.groups[\"Devs\"]" in r["idempotent"], "A:x has ':' - its permission ID cannot be expressed"
    pp = 'module.profiles.module.java_p.'
    assert {pp + 'sonarqube_qualityprofile_activate_rule.this["java:S1"]',
            pp + 'sonarqube_qualityprofile_deactivate_rule.this["java:S2"]'} <= set(r["idempotent"]), "SQ-68: rules are created, not imported"


def test_render() -> None:
    r = classify(planned(MODEL, TFVARS), SNAP)
    assert 'to = module.profiles.module.java_p.sonarqube_qualityprofile.this\n  id = "PK"' in render(r["import"])
    assert render([("x", "Docs ${env}/%{y}")]).endswith('id = "Docs $${env}/%%{y}"\n}\n'), "SQ-38: literal, not an HCL template"


def test_only_creates() -> None:
    r = classify(planned(MODEL, TFVARS), SNAP)
    x = X
    plan = {"resource_changes": [{"mode": "managed", "address": f"{x}sonarqube_project.this", "change": {"actions": ["create"]}},
                                 {"mode": "managed", "address": "module.profiles.module.java_p.sonarqube_qualityprofile.this", "change": {"actions": ["no-op"]}},
                                 {"mode": "managed", "address": "acme_thing.x", "change": {"actions": ["create"]}}]}
    kept, uncovered = only_creates(r, plan)
    assert kept["import"] == [(f"{x}sonarqube_project.this", "A:x?retrieve_badge_token=false")] and not kept["idempotent"], kept
    assert uncovered == ["acme_thing.x"], uncovered


def test_another_environment_is_adopted_without_writing_data(snap: Json, props: Json, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """SQ-94: main's bootstrap generates data/; test's writes only its own imports.tf, from its own raw data."""
    cfg = Config(root=tmp_path)
    for env in ("main", "test"):
        (tmp_path / "environments" / env).mkdir(parents=True)
    run = lambda *argv: cli.main(["--root", str(tmp_path), *argv])  # noqa: E731
    with pytest.raises(SystemExit, match="no model at .*/.bootstrap/main/derived/model.json.*bootstrap main first"):
        run("generate-imports", "--env", "test")

    report, tfvars, model = generate(snap, props)
    Writer(cfg, Workspace.of(cfg)).write(Generated(model, tfvars, report), tmp_path / "r.md", force=False)
    with pytest.raises(SystemExit, match="no raw SonarQube data in .*/.bootstrap/test/raw/sonarqube: run fetch for test first"):
        run("generate-imports", "--env", "test")

    # the test instance: one of main's projects and its gate, another template name, a project of its own
    theirs = fakes.snapshot()
    theirs["projects.json"] = [p for p in theirs["projects.json"] if p["key"] == "org:one"] + [fakes.proj("test:only")]
    theirs["quality_profiles.json"] = [p for p in theirs["quality_profiles.json"] if p["isBuiltIn"]]
    raw = Workspace.of(cfg, "test").snapshot
    raw.mkdir(parents=True)
    for name, data in theirs.items():
        (raw / name).write_text(json.dumps(data))
    (tmp_path / "environments/test/terraform.auto.tfvars.json").write_text(json.dumps({"sonar_host": "https://test", "standard_groups": {"Testers": "reader"}}))
    before = {f: f.read_bytes() for f in sorted(tmp_path.rglob("*")) if f.is_file() and ".bootstrap" not in f.parts}

    run("generate-imports", "--env", "test")
    after = {f: f.read_bytes() for f in sorted(tmp_path.rglob("*")) if f.is_file() and ".bootstrap" not in f.parts}
    imports = tmp_path / "environments/test/imports.tf"
    assert set(after) - set(before) == {imports} and all(after[f] == before[f] for f in before), "no data file, nothing of main's: only test's imports.tf"
    text = imports.read_text()
    assert "to = module.team_s42.module.org_one.sonarqube_project.this" in text and "module.team_s42.module.org_two.sonarqube_project.this" not in text
    assert "to = module.gates.module.strict_gate.sonarqube_qualitygate.this" in text and "java_my_java.sonarqube_qualityprofile.this" not in text
    assert "test_only" not in text, "a project the data files lack is not adopted"
    audit = (tmp_path / ".bootstrap/test/reports/imports.csv").read_text(encoding="utf-8-sig")
    assert "new,module.team_s42.module.org_two.sonarqube_project.this," in audit, "main's project the test instance lacks: created there"
    assert 'import,"module.platform.sonarqube_permissions.template[""Testers""]",Testers:tn_Default template' in audit, "test's own platform data over the base"
    assert not (tmp_path / "environments/main/imports.tf").exists()
