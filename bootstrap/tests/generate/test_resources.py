import pytest
from sonar_iac_bootstrap.generate.imports import classify, planned
from sonar_iac_bootstrap.generate.resources import BY_TYPE, KINDS, Kind, Scope, idx, import_id
from sonar_iac_bootstrap.lib.snapshot import Snapshot

from sonar_iac.common import Json


@pytest.mark.parametrize(("rtype", "values", "server_id", "want"), [
    ("sonarqube_permissions", {"group_name": "G", "project_key": "A:b"}, None, None),
    ("sonarqube_permissions", {"group_name": "G", "template_name": "T"}, None, "G:tn_T"),
    ("sonarqube_new_code_periods", {"project": "A:b"}, None, "newCodePeriod/A:b"),
    ("sonarqube_github_binding", {"project": "A:b", "repository": "o/r"}, None, "A:b/o/r"),
    ("sonarqube_project_links", {"project_key": "A:b"}, None, None),
    ("sonarqube_qualityprofile", {}, "K1", "K1"),
    ("sonarqube_permissions", {"login_name": "User.Mixed0", "project_key": "a"}, None, None),
    ("sonarqube_permissions", {"login_name": "user1", "project_key": "a"}, None, "user1:p_a"),
    ("sonarqube_setting", {"key": "sonar.a"}, None, None),
    ("sonarqube_secured_setting", {"key": "x.secured"}, None, None),
])
def test_import_id(rtype: str, values: Json, server_id: str | None, want: str | None) -> None:
    assert import_id(rtype, values, server_id) == want


def test_kinds_of_one_type_share_lookup_and_id() -> None:
    names = [(k.scope, k.type, k.name) for k in KINDS]
    assert len(names) == len(set(names)), "one kind per resource of a module"
    for k in KINDS:
        first = BY_TYPE[k.type]
        assert (k.exists.__code__, k.import_id.__code__, k.idempotent_create, k.importer) == \
            (first.exists.__code__, first.import_id.__code__, first.idempotent_create, first.importer), k
    assert [k.type for k in KINDS if not k.importer] == ["sonarqube_alm_github"]
    assert import_id("acme_unknown", {}) is None, "a type the registry lacks is not importable"


def test_a_new_kind_is_one_registry_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    webhook = Kind("sonarqube_webhook", Scope.PROJECT, "this", lambda t: [(idx(n), {"project": t.key, "name": n}) for n in t.merged("webhooks")],
                   lambda snap, v: (v["name"] == "old", "W1"), lambda v, sid: f"{sid}/{v['project']}")
    monkeypatch.setattr("sonar_iac_bootstrap.generate.imports.KINDS", [*KINDS, webhook])
    monkeypatch.setitem(BY_TYPE, webhook.type, webhook)
    model: dict[str, Json] = {"data/projects/s1/A_x.yaml": {"key": "A:x", "name": "X", "webhooks": {"old": "u", "new": "u"}}}
    creates = planned(model, {}, {"platform": False, "paths": list(model)})  # no platform resources
    assert [a for a, t, _ in creates if t == "sonarqube_webhook"] == [
        'module.team_s1.module.a_x.sonarqube_webhook.this["old"]', 'module.team_s1.module.a_x.sonarqube_webhook.this["new"]']
    snap = Snapshot({"projects.json": [{"key": "A:x"}]})
    r = classify(creates, snap)
    assert ('module.team_s1.module.a_x.sonarqube_webhook.this["old"]', "W1/A:x") in r["import"]
    assert 'module.team_s1.module.a_x.sonarqube_webhook.this["new"]' in r["new"]
