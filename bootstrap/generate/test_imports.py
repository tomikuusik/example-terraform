import tempfile
from pathlib import Path

from bootstrap.generate.imports import (
    PROJECT,
    Snapshot,
    classify,
    data_options,
    only_creates,
    planned,
    render,
)
from tools.lib.common import dump_yaml


def main() -> None:
    snap = Snapshot({
        "projects.json": [{"key": "A:x", "quality_gate": {"name": "Gate G", "default": False}, "quality_profiles": [{"name": "P", "language": "java"}],
                           "links": [{"id": "L1", "name": "Docs"}], "branches": [{"name": "main"}], "binding": None}],
        "quality_gates.json": [{"name": "Gate G"}], "quality_profiles.json": [{"name": "P", "language": "java", "key": "PK"}],
        "permissions.json": {"templates": [{"name": "T", "id": "T1"}]},
        "instance.json": {"settings": [{"key": "sonar.a"}], "secured_set": []}, "alm.json": {"github": [{"key": "gh"}]},
    })
    files = {
        "data/quality_gates/g.yaml": {"name": "Gate G", "editors": {"groups": ["Leads"]}},
        "data/quality_profiles/java/p.yaml": {"name": "P", "language": "java", "rules": {"activate": {"java:S1": {}}, "deactivate": ["java:S2"]}},
        "data/projects/s1/_team.yml": {"quality_gate": "g", "user_roles": {"ci": "dev"}},
        "data/projects/s1/A_x.yaml": {"key": "A:x", "name": "X", "quality_profiles": {"java": "p"}, "links": {"Docs": "https://x.acme.example"},
                                 "main_branch": "main", "exclude_standard_groups": ["Ops"],
                                 "binding": {"alm": "gh", "repository": "acme/x"}},
        "data/projects/s1/A_new.yaml": {"key": "A:new", "name": "New"},
        "data/projects/s1/A_null.yaml": {"key": "A:null", "name": "Null", "quality_gate": None},
        "data/projects/s1/A_pub.yaml": {"key": "A:pub", "name": "Pub", "visibility": "public", "user_roles": {"bob": "view"}},
    }
    with tempfile.TemporaryDirectory() as tmp:
        for rel, data in files.items():
            Path(tmp, rel).parent.mkdir(parents=True, exist_ok=True)
            Path(tmp, rel).write_text(dump_yaml(data))
        tfvars = {"permission_template_name": "T",
                  "permission_sets": {"dev": ["user", "scan"], "view": ["codeviewer", "user"]}, "standard_groups": {"Devs": "dev", "Ops": "dev"},
                  "settings": {"sonar.a": "1", "sonar.core.serverBaseURL": "https://x"}, "multi_settings": {"sonar.m": ["a"]},
                  "secured_setting_keys": ["sonar.s.secured"],
                  "alm": {"gh": {"url": "u", "app_id": "1", "client_id": "c"}, "gk": {"managed": False}}}
        creates = planned(Path(tmp), tfvars)
    addrs = {a for a, _, _ in creates}
    x = PROJECT.format('"A:x"') + "."
    assert f"{x}sonarqube_permissions.groups[\"Devs\"]" in addrs and f"{x}sonarqube_permissions.groups[\"Ops\"]" not in addrs, "standard groups minus excluded"
    assert f"{x}sonarqube_permissions.users[\"ci\"]" in addrs, "team layer applies"
    assert 'module.stack.module.gate["g"].sonarqube_qualitygate.this' in addrs, "a gate in its module.gate instance"
    assert PROJECT.format('"A:null"') + ".sonarqube_qualitygate_project_association.this[0]" not in addrs, "project null unsets the team gate"
    pub = PROJECT.format('"A:pub"') + ".sonarqube_permissions."
    assert pub + 'users["bob"]' not in addrs and pub + 'users["ci"]' in addrs, "public: a grant of only implicit permissions is left out"
    assert PROJECT.format('"A:new"') + ".sonarqube_qualitygate_project_association.this[0]" in addrs
    assert f"{x}sonarqube_github_binding.this[0]" in addrs, "no edition gating: a binding in the files is planned"
    assert not any(t in a for a in addrs for t in ("usergroup_association.this[\"g|", "sonarqube_rule.", "sonarqube_plugin")), "SQ-21: not managed"
    assert not any('alm_github.this["gk"]' in a for a in addrs), "SQ-52: a key-only integration is never created"
    P = "module.platform."
    assert {P + 'sonarqube_setting.this["sonar.a"]', P + 'sonarqube_setting.this["sonar.core.serverBaseURL"]',
            P + 'sonarqube_secured_setting.this["sonar.s.secured"]'} <= addrs, "settings and secured settings from the tfvars"
    r = classify(creates, snap)
    imported = dict(r["import"])
    assert imported[f"{x}sonarqube_project.this"] == "A:x?retrieve_badge_token=false"
    assert imported[f"{x}sonarqube_qualitygate_project_association.this[0]"] == "Gate G/A:x", "gate by name, from the team layer"
    assert imported[f"{x}sonarqube_qualityprofile_project_association.this[\"java\"]"] == "P/A:x/java"
    assert imported[f"{x}sonarqube_project_links.this[\"Docs\"]"] == "L1/A:x"
    assert imported["module.stack.module.profile[\"java/p\"].sonarqube_qualityprofile.this"] == "PK"
    assert imported["module.platform.sonarqube_permission_template.default"] == "T1"
    assert 'module.platform.sonarqube_setting.this["sonar.a"]' in r["idempotent"], "setting imports fail on 26.11: created instead"
    assert 'module.platform.sonarqube_setting.multi["sonar.m"]' in r["new"], "SQ-17: multi-value instance settings have their own address"
    new = set(r["new"])
    assert PROJECT.format('"A:new"') + ".sonarqube_project.this" in new and f"{x}sonarqube_github_binding.this[0]" in new, r["new"]
    assert r["conflict"] == ['module.platform.sonarqube_alm_github.this["gh"]'], r["conflict"]
    assert f"{x}sonarqube_permissions.groups[\"Devs\"]" in r["idempotent"], "A:x has ':' - its permission ID cannot be expressed"
    pp = 'module.stack.module.profile["java/p"].'
    assert {pp + 'sonarqube_qualityprofile_activate_rule.this["java:S1"]',
            pp + 'sonarqube_qualityprofile_deactivate_rule.this["java:S2"]'} <= set(r["idempotent"]), "SQ-68: rules are created, not imported"
    assert 'to = module.stack.module.profile["java/p"].sonarqube_qualityprofile.this\n  id = "PK"' in render(r["import"])
    assert render([("x", "Docs ${env}/%{y}")]).endswith('id = "Docs $${env}/%%{y}"\n}\n'), "SQ-38: literal, not an HCL template"
    plan = {"resource_changes": [{"mode": "managed", "address": f"{x}sonarqube_project.this", "change": {"actions": ["create"]}},
                                 {"mode": "managed", "address": "module.stack.module.profile[\"java/p\"].sonarqube_qualityprofile.this", "change": {"actions": ["no-op"]}},
                                 {"mode": "managed", "address": "acme_thing.x", "change": {"actions": ["create"]}}]}
    kept, uncovered = only_creates(r, plan)
    assert kept["import"] == [(f"{x}sonarqube_project.this", "A:x?retrieve_badge_token=false")] and not kept["idempotent"], kept
    assert uncovered == ["acme_thing.x"], uncovered
    with tempfile.TemporaryDirectory() as tmp:
        assert data_options(Path(tmp)) == [], "no main.tf: nothing set"
        Path(tmp, "main.tf").write_text('module "data" {\n  source = "x"\n}\n')
        assert data_options(Path(tmp)) == []
        Path(tmp, "main.tf").write_text('module "data" {\n  source = "x"\n  exclude_projects = ["a"]\n  project_overrides = {}\n}\n')
        assert data_options(Path(tmp)) == ["module.data.exclude_projects", "module.data.project_overrides"], "SQ-65"


if __name__ == "__main__":
    main()
