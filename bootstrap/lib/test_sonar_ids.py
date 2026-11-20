from bootstrap.lib.sonar_ids import import_id


def main() -> None:
    assert import_id("sonarqube_permissions", {"group_name": "G", "project_key": "A:b"}) is None
    assert import_id("sonarqube_permissions", {"group_name": "G", "template_name": "T"}) == "G:tn_T"
    assert import_id("sonarqube_rule", {"template_key": "java:S124", "custom_key": "x"}) == "java:x"
    assert import_id("sonarqube_new_code_periods", {"project": "A:b"}) == "newCodePeriod/A:b"
    assert import_id("sonarqube_github_binding", {"project": "A:b", "repository": "o/r"}) == "A:b/o/r"
    assert import_id("sonarqube_project_links", {"project_key": "A:b"}) is None
    assert import_id("sonarqube_qualityprofile", {}, "K1") == "K1"
    # testbed, SonarQube 26.11: these imports fail, so they are created (idempotent) instead
    assert import_id("sonarqube_permissions", {"login_name": "User.Mixed0", "project_key": "a"}) is None
    assert import_id("sonarqube_permissions", {"login_name": "user1", "project_key": "a"}) == "user1:p_a"
    assert import_id("sonarqube_setting", {"key": "sonar.a"}) is None and import_id("sonarqube_secured_setting", {"key": "x.secured"}) is None


if __name__ == "__main__":
    main()
