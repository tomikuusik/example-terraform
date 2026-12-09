import dataclasses

from sonar_iac_bootstrap.settings import Match
from sonar_iac_bootstrap.transform.match_projects import BOUND_ELSEWHERE, match

from sonar_iac.common import Json

CFG = Match()
PROPS: dict[str, Json] = {"acme:pay": {"sof_code": "S1"}, "acme:Search": {"service_id": "7"}, "acme:gone": {"sof_code": "S2"},
                           "acme:shop": {"service_id": "1"}, "other:shop": {"service_id": "2"},
                           "acme:ledger": {"service_id": "3"}, "acme:my_lib": {"service_id": "4"}, "acme:mono": {"service_id": "5"}, "acme:gl": {"service_id": "6"}}


def test_match() -> None:
    cfg, props = CFG, PROPS
    gh = lambda repo: {"binding": {"alm": "github", "key": "gh", "repository": repo}}
    projects: list[Json] = [{"key": k} for k in ["acme:pay", "acme:search", "legacy", "FOO_shop", "FOO:ledger", "BAR_ledger", "FOO_my_lib", "acme:other"]]
    projects += [{"key": "X_weird_name"} | gh("other/shop"),
                 {"key": "MONO:a"} | gh("acme/mono"), {"key": "MONO:b"} | gh("acme/mono"),
                 {"key": "ext"} | gh("elsewhere/x"),
                 {"key": "GL_gl"} | {"binding": {"alm": "gitlab", "repository": "g/gl"}}]
    out, report = match(projects, props, cfg)
    assert out["acme:pay"] == {"sof_code": "S1", "repo": "acme:pay", "via": cfg.key_patterns[0], "suggested_binding": "acme/pay"}, out
    assert out["acme:search"]["service_id"] == "7", "case is ignored by default"
    assert out["FOO_my_lib"]["repo"] == "acme:my_lib", "FOO_ prefix; '_' inside the repo name stays"
    assert out["X_weird_name"] == {"service_id": "2", "repo": "other:shop", "via": "binding"}, "bound: no suggestion"
    assert "conflict" not in out["MONO:a"] and out["MONO:b"]["service_id"] == "5", "several bound projects = monorepo"
    assert "ext" not in out and report[BOUND_ELSEWHERE] == ["ext -> elsewhere/x"], report
    assert out["GL_gl"] == {"service_id": "6", "repo": "acme:gl", "via": cfg.key_patterns[1]}, "GitLab-bound: matched by key, no GitHub suggestion"
    assert "service_id" not in out["FOO_shop"] and "2 repositories" in out["FOO_shop"]["conflict"], out["FOO_shop"]
    assert out["FOO:ledger"]["service_id"] == "3" and "BAR_ledger" in out["FOO:ledger"]["conflict"], out["FOO:ledger"]
    assert "suggested_binding" not in out["FOO:ledger"], "no suggestion for conflicts"
    assert report["GitHub repositories without a SonarQube project"] == ["acme:gone"], report
    assert report["SonarQube projects without a GitHub repository"] == ["acme:other", "ext", "legacy"], report


def test_ignore_case_false_matches_exactly() -> None:
    strict, _ = match([{"key": "acme:search"}], PROPS, dataclasses.replace(CFG, ignore_case=False))
    assert strict == {}, "ignore_case: false matches exactly"


def test_a_key_pattern_without_a_repo_group_is_a_configuration_error() -> None:
    import pytest

    from sonar_iac.config import ConfigError

    with pytest.raises(ConfigError, match="repo"):
        match([{"key": "acme:pay"}], PROPS, dataclasses.replace(CFG, key_patterns=["^acme:(.+)$"]))
