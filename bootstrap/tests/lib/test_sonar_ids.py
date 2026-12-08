import pytest
from sonar_iac_bootstrap.lib.sonar_ids import import_id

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
