import tempfile
from pathlib import Path

from bootstrap.generate.moved import (
    BEGIN,
    CONFIG,
    Moves,
    config_address,
    import_id,
    load_rules,
    plan_moves,
    render,
    resource_address,
    write_files,
)
from bootstrap.lib import sonar_ids
from tools.lib.common import Json


def main() -> None:
    rules, forget = load_rules(CONFIG["config"])
    tpl = {"mode": "managed", "type": "sonarqube_permission_template", "address": "sonarqube_permission_template.t", "values": {"id": "T1", "name": "Tpl"}}

    def rc(a: str, t: str, acts: list[str], before: Json | None = None, after: Json | None = None) -> Json:
        return {"mode": "managed", "address": a, "type": t, "change": {"actions": acts, "before": before, "after": after, "after_unknown": {}}}

    plan = {"prior_state": {"values": {"root_module": {"resources": [tpl]}}}, "resource_changes": [
        rc('module.old.sonarqube_project.this["A:x"]', "sonarqube_project", ["delete"], {"project": "A:x", "name": "X"}),
        rc('sonarqube_project.p["A:gone"]', "sonarqube_project", ["delete"], {"project": "A:gone", "name": "Gone"}),
        rc('sonarqube_permissions.g["G"]', "sonarqube_permissions", ["delete"], {"group_name": "G", "template_id": "T1"}),
        rc('sonarqube_permissions.h["G"]', "sonarqube_permissions", ["delete"], {"group_name": "G", "project_key": "Tpl"}),
        rc('module.new["a"].sonarqube_project.this[0]', "sonarqube_project", ["create"], after={"project": "A:x", "name": "X"}),
        rc('module.p.sonarqube_permissions.t["G"]', "sonarqube_permissions", ["create"], after={"group_name": "G", "template_name": "Tpl"}),
        rc("sonarqube_unknown.u", "sonarqube_unknown", ["delete"], {"id": "1"}),
    ]}
    r = plan_moves(plan, rules)
    assert r.moved == [('module.old.sonarqube_project.this["A:x"]', 'module.new["a"].sonarqube_project.this[0]')], r
    # template_id resolved to the name, then template_id differs (force-new) -> import by name
    assert r.imports == [('module.p.sonarqube_permissions.t["G"]', "G:tn_Tpl", 'sonarqube_permissions.g["G"]', ["template_id"])], r
    assert r.removed == {"sonarqube_permissions.g"}, r
    # project_key=Tpl must not match template_name=Tpl; A:gone has no partner; unknown type
    assert sorted(u.split()[0] for u in r.unmatched) == ['sonarqube_permissions.h["G"]', 'sonarqube_project.p["A:gone"]', "sonarqube_unknown.u"], r
    assert import_id(rules["sonarqube_permissions"], {"group_name": "G", "project_key": "PAY:x"}, {}) is None, "':' in key must be rejected"
    assert import_id(rules["sonarqube_webhook"], {}, {"id": "W1"}) == "W1"
    # SQ-5: both encodings of the jdamata import IDs agree (moved_rules.toml has no sonarqube_rule table: rules never move)
    for rtype, v in [("sonarqube_permissions", {"group_name": "G", "project_key": "pay"}), ("sonarqube_permissions", {"group_name": "G", "project_key": "PAY:x"}),
                     ("sonarqube_permissions", {"login_name": "u", "template_name": "Tpl"}), ("sonarqube_permissions", {"group_name": "G"}),
                     ("sonarqube_project", {"project": "A:x"}), ("sonarqube_qualitygate", {"name": "Q"}),
                     ("sonarqube_qualitygate_project_association", {"gatename": "Q", "projectkey": "A:x"}),
                     ("sonarqube_qualityprofile_project_association", {"quality_profile": "P", "project": "A:x", "language": "java"}),
                     ("sonarqube_setting", {"key": "sonar.a"}), ("sonarqube_application", {"key": "app"}),
                     ("sonarqube_portfolio", {"key": "pf"}), ("sonarqube_permission_template_default", {"qualifier": "TRK"})]:  # mixed-case logins: sonar_ids only (moves of user grants are rare)
        assert import_id(rules[rtype], v, {}) == sonar_ids.import_id(rtype, v), (rtype, v)
    # SQ-49: one rule per managed type; same identity -> moved, a force-new difference -> import or unmatched
    for rtype, v, changed in [
        ("sonarqube_alm_github", {"key": "gh", "url": "u", "app_id": "1", "client_id": "c", "client_secret": "s", "private_key": "k"}, {"client_secret": "s2"}),
        ("sonarqube_application", {"key": "app", "name": "App"}, None),
        ("sonarqube_portfolio", {"key": "pf", "name": "PF", "visibility": "public"}, {"visibility": "private"}),
        ("sonarqube_permission_template_default", {"qualifier": "TRK", "template_id": "T1"}, None),
        ("sonarqube_qualityprofile_usergroup_association", {"profile_name": "P", "language": "java", "group_name": "G"}, None),
        ("sonarqube_secured_setting", {"key": "sonar.x.secured", "value": "v"}, None),
    ]:
        old, new = rc(f"{rtype}.old", rtype, ["delete"], v), rc(f"module.m.{rtype}.new", rtype, ["create"], after=v)
        assert plan_moves({"resource_changes": [old, new]}, rules).moved == [(f"{rtype}.old", f"module.m.{rtype}.new")], rtype
        if changed:
            rx = plan_moves({"resource_changes": [old, rc(f"module.m.{rtype}.new", rtype, ["create"], after=v | changed)]}, rules)
            assert not rx.moved and (rx.imports or "not importable" in rx.unmatched[0]), (rtype, rx)
    other = rc("module.m.q.new", "sonarqube_qualityprofile_usergroup_association", ["create"], after={"profile_name": "P", "language": "java", "login_name": "G"})
    assert not plan_moves({"resource_changes": [rc("q.old", "sonarqube_qualityprofile_usergroup_association", ["delete"],
                                                   {"profile_name": "P", "language": "java", "group_name": "G"}), other]}, rules).moved, "group G is not user G"
    assert resource_address('module.a["x"].b.c["k"]') == 'module.a["x"].b.c'
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "moved.tf").write_text("# hand-written history\nmoved {\n  from = a.b\n  to   = a.c\n}\n")
        write_files(r, root)
        once = (root / "moved.tf").read_text()
        write_files(r, root)
        assert (root / "moved.tf").read_text() == once, "not idempotent"
        assert once.startswith("# hand-written history") and once.count("moved {") == 2, once
        write_files(Moves(), root)
        assert BEGIN not in (root / "moved.tf").read_text(), "empty result must remove the region"
        bad = root / "bad.toml"
        bad.write_text('[types.x]\nidentity = ["a"]\nidentiy = ["b"]\n')
        try:
            load_rules(str(bad))
            raise AssertionError("a typo in the config must fail")
        except SystemExit:
            pass
    # [[forget]]: built-in "Sonar way" assignments the new code does not manage -> removed, not destroyed
    gate = lambda a, acts, gatename: rc(a, "sonarqube_qualitygate_project_association", acts, {"projectkey": "A:x", "gatename": gatename})  # noqa: E731
    plan3 = {"resource_changes": [
        gate('module.old["A:x"].sonarqube_qualitygate_project_association.this', ["delete"], "Sonar way"),
        gate('module.old["A:y"].sonarqube_qualitygate_project_association.this', ["delete"], "Strict"),
        gate('module.keep.sonarqube_qualitygate_project_association.this["A:z"]', ["delete"], "Sonar way"),
        gate('module.keep.sonarqube_qualitygate_project_association.this["A:w"]', ["no-op"], "Sonar way"),
    ]}
    r3 = plan_moves(plan3, rules, forget)
    assert set(r3.forgotten) == {'module.old["A:x"].sonarqube_qualitygate_project_association.this'}, r3
    # a whole provider (e.g. an in-house one the new code does not use): forgotten whatever the type
    custom = {"mode": "managed", "address": "acme_sonar_report.weekly", "type": "acme_sonar_report", "provider_name": "artifactory.acme.example/acme/sonar",
              "change": {"actions": ["delete"], "before": {"id": "1"}}}
    r5 = plan_moves(plan3, rules, forget, forget_unmatched=True)
    assert set(r5.forgotten) == {'module.old["A:x"].sonarqube_qualitygate_project_association.this',
                                    'module.old["A:y"].sonarqube_qualitygate_project_association.this'}, r5
    assert len(r5.unmatched) == 1 and "still in the configuration" in r5.unmatched[0], "removed {} still impossible there"
    assert "--forget-unmatched" in r5.forgotten['module.old["A:y"].sonarqube_qualitygate_project_association.this']
    r4 = plan_moves({"resource_changes": [custom]}, rules, [{"provider": r"artifactory\.acme\.example/.*"}])
    assert list(r4.forgotten) == ["acme_sonar_report.weekly"] and not r4.unmatched, r4
    assert plan_moves({"resource_changes": [custom]}, rules, forget).unmatched, "without a provider rule: unmatched"
    # same type name in another provider: never a move (OpenTofu refuses cross-provider moves) - forgotten, then imported
    old_p = rc('module.old.sonarqube_project.this["A:x"]', "sonarqube_project", ["delete"], {"project": "A:x", "name": "X"}) | {"provider_name": "registry.example.com/acme/sonarqube"}
    new_p = rc('module.new["a"].sonarqube_project.this[0]', "sonarqube_project", ["create"], after={"project": "A:x", "name": "X"}) | {"provider_name": "registry.opentofu.org/jdamata/sonarqube"}
    r6 = plan_moves({"resource_changes": [old_p, new_p]}, rules)
    assert not r6.moved and "another provider" in r6.unmatched[0], r6
    r7 = plan_moves({"resource_changes": [old_p, new_p]}, rules, [{"provider": r"registry\.example\.com/acme/.*"}])
    assert not r7.moved and list(r7.forgotten) == ["module.old.sonarqube_project.this"] and not r7.unmatched, r7
    assert sorted(u.split()[0] for u in r3.unmatched) == ['module.keep.sonarqube_qualitygate_project_association.this["A:z"]',
                                                             'module.old["A:y"].sonarqube_qualitygate_project_association.this'], r3
    assert "still in the configuration" in next(u for u in r3.unmatched if "A:z" in u), "removed {} cannot target a resource still in config"
    # SQ-50: a resource declared with zero instances (alm = {}) has no change, but removed {} still can't target it
    alm = rc('module.stack.module.platform.sonarqube_alm_github.this["gh"]', "sonarqube_alm_github", ["delete"], {"key": "gh"})
    conf = {"root_module": {"module_calls": {"stack": {"module": {"module_calls": {"platform": {"module": {"resources": [
        {"address": "sonarqube_alm_github.this", "mode": "managed", "type": "sonarqube_alm_github"}]}}}}}}}}
    r8 = plan_moves({"resource_changes": [alm], "configuration": conf}, rules, [{"type": "sonarqube_alm_github"}])
    assert not r8.forgotten and "still in the configuration" in r8.unmatched[0], r8
    assert list(plan_moves({"resource_changes": [alm]}, rules, [{"type": "sonarqube_alm_github"}]).forgotten) == [resource_address(alm["address"])]
    assert config_address('module.a["x]"].b.c[0]') == "module.a.b.c"
    assert 'removed {\n  from = module.old["A:x"].sonarqube_qualitygate_project_association.this' in render(r3)["moved.tf"]


if __name__ == "__main__":
    main()
