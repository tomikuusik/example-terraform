import tempfile
from pathlib import Path

from bootstrap.generate.config.context import platform_key
from bootstrap.generate.config.write import write_platform
from bootstrap.generate.imports import (
    PROJECT,
    Snapshot,
    classify,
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
        platform_key("conventions"): {"permission_sets": {"dev": ["user", "scan"], "view": ["codeviewer", "user"]}, "standard_groups": {"Devs": "dev", "Ops": "dev"}, "standard_tags": []},
        # plugins, gate editors, profile rules: stale fields (SQ-21), must produce nothing
        platform_key("instance"): {"settings": {"sonar.a": "1"}, "multi_settings": {"sonar.m": ["a"]}, "plugins": ["x"]},
        "data/quality_gates/g.yaml": {"name": "Gate G", "editors": {"groups": ["Leads"]}},
        "data/quality_profiles/java/p.yaml": {"name": "P", "language": "java", "rules": {"activate": {"java:S1": {}}}},
        platform_key("alm"): {"gh": {}, "gk": {"managed": False}},  # gh's details: the overlay
        "data/projects/s1/_defaults.yml": {"quality_gate": "g", "user_roles": {"ci": "dev"}},
        "data/projects/pay/_defaults.yml": {"user_roles": {"ops": "view"}, "visibility": "public"},  # view: only codeviewer + user
        "data/projects/pay/web/_defaults.yml": {"visibility": "private"},
        "data/projects/pay/web/_application.yml": {"key": "pay-web", "name": "Pay Web"},
        "data/projects/pay/web/A_deep.yaml": {"key": "A:deep", "name": "Deep"},
        "data/projects/s1/A_x.yaml": {"key": "A:x", "name": "X", "quality_profiles": {"java": "p"}, "links": {"Docs": "https://x.acme.example"},
                                 "main_branch": "main", "exclude_standard_groups": ["Ops"],
                                 "binding": {"alm": "gh", "repository": "acme/x"}},
        "data/projects/s1/A_new.yaml": {"key": "A:new", "name": "New"},
        "data/projects/s1/A_null.yaml": {"key": "A:null", "name": "Null", "quality_gate": None},  # SQ-8: unsets the team gate
        "data/projects/s1/A_pub.yaml": {"key": "A:pub", "name": "Pub", "visibility": "public", "user_roles": {"bob": "view"}},
    }
    with tempfile.TemporaryDirectory() as tmp:
        write_platform(Path(tmp), {k.split("#")[1]: v for k, v in files.items() if "#" in k})
        for rel, data in files.items():
            if "#" in rel:
                continue
            Path(tmp, rel).parent.mkdir(parents=True, exist_ok=True)
            Path(tmp, rel).write_text(dump_yaml(data))
        overlay = {"alm": {"gh": {"url": "u", "app_id": "1", "client_id": "c"}},
                   "instance": {"settings": {"sonar.core.serverBaseURL": "https://x"}, "secured_settings": ["sonar.s.secured"]}}
        creates = planned(Path(tmp), {"permission_template_name": "T", "overlay": overlay})
    addrs = {a for a, _, _ in creates}
    x = PROJECT.format('"A:x"') + "."
    assert f"{x}sonarqube_permissions.groups[\"Devs\"]" in addrs and f"{x}sonarqube_permissions.groups[\"Ops\"]" not in addrs, "standard groups minus excluded"
    assert f"{x}sonarqube_permissions.users[\"ci\"]" in addrs, "team layer applies"
    assert PROJECT.format('"A:null"') + ".sonarqube_qualitygate_project_association.this[0]" not in addrs, "project null unsets the team gate"
    pub = PROJECT.format('"A:pub"') + ".sonarqube_permissions."
    assert pub + 'users["bob"]' not in addrs and pub + 'users["ci"]' in addrs, "public: a grant of only implicit permissions is left out"
    assert PROJECT.format('"A:new"') + ".sonarqube_qualitygate_project_association.this[0]" in addrs
    deep = PROJECT.format('"A:deep"') + ".sonarqube_permissions."
    assert deep + 'users["ops"]' in addrs, "nested folders: the outer folder's defaults apply, the inner one's visibility wins"
    assert "module.stack.sonarqube_application.this[\"pay-web\"]" in addrs, "a folder application"
    assert f"{x}sonarqube_github_binding.this[0]" in addrs, "no edition gating: a binding in the files is planned"
    assert not any(t in a for a in addrs for t in ("usergroup_association.this[\"g|", "activate_rule", "sonarqube_rule", "sonarqube_plugin")), "SQ-21: not managed"
    assert not any('alm_github.this["gk"]' in a for a in addrs), "SQ-52: a key-only integration is never created"
    P = "module.platform."
    assert {P + 'sonarqube_setting.this["sonar.a"]', P + 'sonarqube_setting.this["sonar.core.serverBaseURL"]',
            P + 'sonarqube_secured_setting.this["sonar.s.secured"]'} <= addrs, "the overlay's settings merge with the defaults'"
    r = classify(creates, snap)
    imported = dict(r["import"])
    assert imported[f"{x}sonarqube_project.this"] == "A:x?retrieve_badge_token=false"
    assert imported[f"{x}sonarqube_qualitygate_project_association.this[0]"] == "Gate G/A:x", "gate by name, from the team layer"
    assert imported[f"{x}sonarqube_qualityprofile_project_association.this[\"java\"]"] == "P/A:x/java"
    assert imported[f"{x}sonarqube_project_links.this[\"Docs\"]"] == "L1/A:x"
    assert imported["module.stack.sonarqube_qualityprofile.this[\"java/p\"]"] == "PK"
    assert imported["module.platform.sonarqube_permission_template.default"] == "T1"
    assert 'module.platform.sonarqube_setting.this["sonar.a"]' in r["idempotent"], "setting imports fail on 26.11: created instead"
    assert 'module.platform.sonarqube_setting.multi["sonar.m"]' in r["new"], "SQ-17: multi-value instance settings have their own address"
    new = set(r["new"])
    assert PROJECT.format('"A:new"') + ".sonarqube_project.this" in new and f"{x}sonarqube_github_binding.this[0]" in new, r["new"]
    assert r["conflict"] == ['module.platform.sonarqube_alm_github.this["gh"]'], r["conflict"]
    assert f"{x}sonarqube_permissions.groups[\"Devs\"]" in r["idempotent"], "A:x has ':' - its permission ID cannot be expressed"
    assert 'to = module.stack.sonarqube_qualityprofile.this["java/p"]\n  id = "PK"' in render(r["import"])
    assert render([("x", "Docs ${env}/%{y}")]).endswith('id = "Docs $${env}/%%{y}"\n}\n'), "SQ-38: literal, not an HCL template"
    # --only-creates: an existing state manages most already; import only what the plan creates
    plan = {"resource_changes": [{"mode": "managed", "address": f"{x}sonarqube_project.this", "change": {"actions": ["create"]}},
                                 {"mode": "managed", "address": "module.stack.sonarqube_qualityprofile.this[\"java/p\"]", "change": {"actions": ["no-op"]}},
                                 {"mode": "managed", "address": "acme_thing.x", "change": {"actions": ["create"]}}]}
    kept, uncovered = only_creates(r, plan)
    assert kept["import"] == [(f"{x}sonarqube_project.this", "A:x?retrieve_badge_token=false")] and not kept["idempotent"], kept
    assert uncovered == ["acme_thing.x"], uncovered


if __name__ == "__main__":
    main()
