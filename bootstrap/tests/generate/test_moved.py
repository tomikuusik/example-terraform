from pathlib import Path

import pytest
from sonar_iac_bootstrap.generate import resources
from sonar_iac_bootstrap.generate.moved import (
    BEGIN,
    RULES_FILE,
    Moves,
    config_address,
    import_id,
    load_rules,
    plan_moves,
    render,
    resource_address,
    write_files,
)

from sonar_iac.common import Json

RULES, FORGET = load_rules(RULES_FILE)
TPL = {"mode": "managed", "type": "sonarqube_permission_template", "address": "sonarqube_permission_template.t", "values": {"id": "T1", "name": "Tpl"}}
ASSOCIATION = "sonarqube_qualityprofile_usergroup_association"


def rc(a: str, t: str, acts: list[str], before: Json | None = None, after: Json | None = None) -> Json:
    return {"mode": "managed", "address": a, "type": t, "change": {"actions": acts, "before": before, "after": after, "after_unknown": {}}}


def gate(a: str, acts: list[str], gatename: str) -> Json:
    return rc(a, "sonarqube_qualitygate_project_association", acts, {"projectkey": "A:x", "gatename": gatename})


PLAN: Json = {"prior_state": {"values": {"root_module": {"resources": [TPL]}}}, "resource_changes": [
    rc('module.old.sonarqube_project.this["A:x"]', "sonarqube_project", ["delete"], {"project": "A:x", "name": "X"}),
    rc('sonarqube_project.p["A:gone"]', "sonarqube_project", ["delete"], {"project": "A:gone", "name": "Gone"}),
    rc('sonarqube_permissions.g["G"]', "sonarqube_permissions", ["delete"], {"group_name": "G", "template_id": "T1"}),
    rc('sonarqube_permissions.h["G"]', "sonarqube_permissions", ["delete"], {"group_name": "G", "project_key": "Tpl"}),
    rc('module.new["a"].sonarqube_project.this[0]', "sonarqube_project", ["create"], after={"project": "A:x", "name": "X"}),
    rc('module.p.sonarqube_permissions.t["G"]', "sonarqube_permissions", ["create"], after={"group_name": "G", "template_name": "Tpl"}),
    rc("sonarqube_unknown.u", "sonarqube_unknown", ["delete"], {"id": "1"}),
]}
GATES: Json = {"resource_changes": [
    gate('module.old["A:x"].sonarqube_qualitygate_project_association.this', ["delete"], "Sonar way"),
    gate('module.old["A:y"].sonarqube_qualitygate_project_association.this', ["delete"], "Strict"),
    gate('module.keep.sonarqube_qualitygate_project_association.this["A:z"]', ["delete"], "Sonar way"),
    gate('module.keep.sonarqube_qualitygate_project_association.this["A:w"]', ["no-op"], "Sonar way"),
]}
CUSTOM: Json = {"mode": "managed", "address": "acme_sonar_report.weekly", "type": "acme_sonar_report", "provider_name": "artifactory.acme.example/acme/sonar",
                "change": {"actions": ["delete"], "before": {"id": "1"}}}


def test_plan_moves() -> None:
    r = plan_moves(PLAN, RULES)
    assert r.moved == [('module.old.sonarqube_project.this["A:x"]', 'module.new["a"].sonarqube_project.this[0]')], r
    assert r.imports == [('module.p.sonarqube_permissions.t["G"]', "G:tn_Tpl", 'sonarqube_permissions.g["G"]', ["template_id"])], r
    assert r.removed == {"sonarqube_permissions.g"}, r
    assert sorted(u.split()[0] for u in r.unmatched) == ['sonarqube_permissions.h["G"]', 'sonarqube_project.p["A:gone"]', "sonarqube_unknown.u"], r


def test_import_id() -> None:
    assert import_id(RULES["sonarqube_permissions"], {"group_name": "G", "project_key": "PAY:x"}, {}) is None, "':' in key must be rejected"
    assert import_id(RULES["sonarqube_webhook"], {}, {"id": "W1"}) == "W1"


@pytest.mark.parametrize(("rtype", "v"), [
    ("sonarqube_permissions", {"group_name": "G", "project_key": "pay"}), ("sonarqube_permissions", {"group_name": "G", "project_key": "PAY:x"}),
    ("sonarqube_permissions", {"login_name": "u", "template_name": "Tpl"}), ("sonarqube_permissions", {"group_name": "G"}),
    ("sonarqube_project", {"project": "A:x"}), ("sonarqube_qualitygate", {"name": "Q"}),
    ("sonarqube_qualitygate_project_association", {"gatename": "Q", "projectkey": "A:x"}),
    ("sonarqube_qualityprofile_project_association", {"quality_profile": "P", "project": "A:x", "language": "java"}),
    ("sonarqube_setting", {"key": "sonar.a"}), ("sonarqube_application", {"key": "app"}),
    ("sonarqube_portfolio", {"key": "pf"}), ("sonarqube_permission_template_default", {"qualifier": "TRK"})])
def test_import_id_is_the_generators(rtype: str, v: Json) -> None:
    assert import_id(RULES[rtype], v, {}) == resources.import_id(rtype, v), (rtype, v)


@pytest.mark.parametrize(("rtype", "v", "changed"), [
    ("sonarqube_alm_github", {"key": "gh", "url": "u", "app_id": "1", "client_id": "c", "client_secret": "s", "private_key": "k"}, {"client_secret": "s2"}),
    ("sonarqube_application", {"key": "app", "name": "App"}, None),
    ("sonarqube_portfolio", {"key": "pf", "name": "PF", "visibility": "public"}, {"visibility": "private"}),
    ("sonarqube_permission_template_default", {"qualifier": "TRK", "template_id": "T1"}, None),
    (ASSOCIATION, {"profile_name": "P", "language": "java", "group_name": "G"}, None),
    ("sonarqube_secured_setting", {"key": "sonar.x.secured", "value": "v"}, None),
])
def test_the_same_object_moves(rtype: str, v: Json, changed: Json | None) -> None:
    old, new = rc(f"{rtype}.old", rtype, ["delete"], v), rc(f"module.m.{rtype}.new", rtype, ["create"], after=v)
    assert plan_moves({"resource_changes": [old, new]}, RULES).moved == [(f"{rtype}.old", f"module.m.{rtype}.new")], rtype
    if changed:
        rx = plan_moves({"resource_changes": [old, rc(f"module.m.{rtype}.new", rtype, ["create"], after=v | changed)]}, RULES)
        assert not rx.moved and (rx.imports or "not importable" in rx.unmatched[0]), (rtype, rx)


def test_a_group_is_not_a_user() -> None:
    other = rc("module.m.q.new", ASSOCIATION, ["create"], after={"profile_name": "P", "language": "java", "login_name": "G"})
    assert not plan_moves({"resource_changes": [rc("q.old", ASSOCIATION, ["delete"], {"profile_name": "P", "language": "java", "group_name": "G"}), other]},
                          RULES).moved, "group G is not user G"


def test_addresses() -> None:
    assert resource_address('module.a["x"].b.c["k"]') == 'module.a["x"].b.c'
    assert config_address('module.a["x]"].b.c[0]') == "module.a.b.c"


def test_write_files(tmp_path: Path) -> None:
    r = plan_moves(PLAN, RULES)
    (tmp_path / "moved.tf").write_text("# hand-written history\nmoved {\n  from = a.b\n  to   = a.c\n}\n")
    write_files(r, tmp_path)
    once = (tmp_path / "moved.tf").read_text()
    write_files(r, tmp_path)
    assert (tmp_path / "moved.tf").read_text() == once, "not idempotent"
    assert once.startswith("# hand-written history") and once.count("moved {") == 2, once
    write_files(Moves(), tmp_path)
    assert BEGIN not in (tmp_path / "moved.tf").read_text(), "empty result must remove the region"
    (tmp_path / "moved.tf").write_text(BEGIN + "moved {\n  from = a.b\n  to   = a.c\n}\n")
    with pytest.raises(SystemExit, match="without"):
        write_files(r, tmp_path)


def test_a_typo_in_the_rules_fails(tmp_path: Path) -> None:
    bad = tmp_path / "bad.toml"
    bad.write_text('[types.x]\nidentity = ["a"]\nidentiy = ["b"]\n')
    with pytest.raises(SystemExit):
        load_rules(str(bad))


def test_forget_rules() -> None:
    r3 = plan_moves(GATES, RULES, FORGET)
    assert set(r3.forgotten) == {"module.old.sonarqube_qualitygate_project_association.this"}, "removed takes no instance keys"

    assert sorted(u.split()[0] for u in r3.unmatched) == ['module.keep.sonarqube_qualitygate_project_association.this["A:z"]',
                                                             'module.old["A:y"].sonarqube_qualitygate_project_association.this'], r3
    assert "still in the configuration" in next(u for u in r3.unmatched if "A:z" in u), "removed {} cannot target a resource still in config"
    assert "removed {\n  from = module.old.sonarqube_qualitygate_project_association.this" in render(r3)["moved.tf"]


def test_forget_unmatched() -> None:
    r5 = plan_moves(GATES, RULES, FORGET, forget_unmatched=True)
    assert set(r5.forgotten) == {"module.old.sonarqube_qualitygate_project_association.this"}, r5
    assert len(r5.unmatched) == 1 and "still in the configuration" in r5.unmatched[0], "removed {} still impossible there"
    assert "--forget-unmatched" in r5.forgotten["module.old.sonarqube_qualitygate_project_association.this"]


def test_an_old_rule_activation_without_a_partner_is_forgotten() -> None:
    """manage_profile_rules: false plans no rule resources, so an activation in an old state has no partner."""
    old = rc('module.old.sonarqube_qualityprofile_activate_rule.this["java:S1"]', "sonarqube_qualityprofile_activate_rule", ["delete"],
             {"key": "PK", "rule": "java:S1"})
    r = plan_moves({"resource_changes": [old]}, RULES, forget_unmatched=True)
    assert set(r.forgotten) == {"module.old.sonarqube_qualityprofile_activate_rule.this"} and not r.unmatched and not r.moved, r


def test_forget_by_provider() -> None:
    r4 = plan_moves({"resource_changes": [CUSTOM]}, RULES, [{"provider": r"artifactory\.acme\.example/.*"}])
    assert list(r4.forgotten) == ["acme_sonar_report.weekly"] and not r4.unmatched, r4
    assert plan_moves({"resource_changes": [CUSTOM]}, RULES, FORGET).unmatched, "without a provider rule: unmatched"
    old_p = rc('module.old.sonarqube_project.this["A:x"]', "sonarqube_project", ["delete"], {"project": "A:x", "name": "X"}) | {"provider_name": "registry.example.com/acme/sonarqube"}
    new_p = rc('module.new["a"].sonarqube_project.this[0]', "sonarqube_project", ["create"], after={"project": "A:x", "name": "X"}) | {"provider_name": "registry.opentofu.org/jdamata/sonarqube"}
    r6 = plan_moves({"resource_changes": [old_p, new_p]}, RULES)
    assert not r6.moved and "another provider" in r6.unmatched[0], r6
    r7 = plan_moves({"resource_changes": [old_p, new_p]}, RULES, [{"provider": r"registry\.example\.com/acme/.*"}])
    assert not r7.moved and list(r7.forgotten) == ["module.old.sonarqube_project.this"] and not r7.unmatched, r7


def test_a_resource_still_in_the_configuration_is_not_forgotten() -> None:
    alm = rc('module.stack.sonarqube_alm_github.this["gh"]', "sonarqube_alm_github", ["delete"], {"key": "gh"})
    conf = {"root_module": {"module_calls": {"stack": {"module": {"resources": [
        {"address": "sonarqube_alm_github.this", "mode": "managed", "type": "sonarqube_alm_github"}]}}}}}
    r8 = plan_moves({"resource_changes": [alm], "configuration": conf}, RULES, [{"type": "sonarqube_alm_github"}])
    assert not r8.forgotten and "still in the configuration" in r8.unmatched[0], r8
    assert list(plan_moves({"resource_changes": [alm]}, RULES, [{"type": "sonarqube_alm_github"}]).forgotten) == [resource_address(alm["address"])]


OFFICIAL = "registry.opentofu.org/jdamata/sonarqube"


def catch_all(provider: str, name: str = "X") -> Json:
    old = rc('module.proj["A:x"].sonarqube_project.this', "sonarqube_project", ["delete"], {"project": "A:x", "name": name}) | {"provider_name": provider}
    new = rc('module.unmanaged.sonarqube_project.this["A:x"]', "sonarqube_project", ["no-op"], after={"project": "A:x", "name": "X"}) | {"provider_name": OFFICIAL}
    new["change"]["importing"] = {"id": "A:x?retrieve_badge_token=false"}
    return {"resource_changes": [old, new]}


def test_a_catch_all_import_is_a_partner() -> None:
    r = plan_moves(catch_all(OFFICIAL), RULES)
    assert r.moved == [('module.proj["A:x"].sonarqube_project.this', 'module.unmanaged.sonarqube_project.this["A:x"]')] and not r.unmatched, r
    renamed = plan_moves(catch_all(OFFICIAL, "Old name"), RULES)
    assert not renamed.moved and not renamed.imports and list(renamed.forgotten) == ["module.proj.sonarqube_project.this"], "its own import block adopts it"


def test_a_catch_all_project_of_another_provider_is_forgotten() -> None:
    other = catch_all("example.com/acme/sonarqube")
    assert "another provider" in plan_moves(other, RULES).unmatched[0]
    r = plan_moves(other, RULES, forget_unmatched=True)
    assert not r.moved and list(r.forgotten) == ["module.proj.sonarqube_project.this"] and not r.unmatched, r


def test_another_gate_forgets_the_old_assignment() -> None:
    new = rc('module.unmanaged.sonarqube_qualitygate_project_association.this["A:x"]', "sonarqube_qualitygate_project_association", ["create"],
             after={"projectkey": "A:x", "gatename": "Strict"})
    same = plan_moves({"resource_changes": [gate("a.b", ["delete"], "Strict"), new]}, RULES)
    assert same.moved == [("a.b", new["address"])], same
    other = plan_moves({"resource_changes": [gate("a.b", ["delete"], "Old"), new]}, RULES)
    assert not other.moved and not other.imports and list(other.forgotten) == ["a.b"], "an import would read the old gate and plan a replace"
