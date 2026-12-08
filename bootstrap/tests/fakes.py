"""A fake SonarQube snapshot (what sonar-iac-bootstrap fetch-sonarqube saves) and GitHub match, for the generator's tests."""

import dataclasses
from typing import Any

from sonar_iac_bootstrap.generate.config.model import Report
from sonar_iac_bootstrap.generate.config.run import Generator
from sonar_iac_bootstrap.lib.snapshot import Snapshot
from sonar_iac_bootstrap.settings import Settings

from sonar_iac.common import Json

RECENT = "2026-11-01T10:00:00+0000"


def active(inherit: str = "NONE", severity: str = "MAJOR", params: dict[str, str] | None = None, default_severity: str = "MAJOR") -> Json:
    """One entry of a profile's active_rules, as the fetch saves it."""
    return {"inherit": inherit, "severity": severity, "params": params or {"max": "10", "fmt": "x"},
            "default_severity": default_severity, "default_params": {"max": "10", "fmt": "x"}}


def proj(key: str, **kw: Any) -> Json:
    """One entry of projects.json: a private, recently analyzed project with one group."""
    return {"key": key, "name": key, "visibility": "private", "tags": [], "quality_gate": {"name": "Sonar way", "default": True},
            "quality_profiles": [], "groups": [{"name": "Devs", "permissions": ["codeviewer", "user"]}], "users": [],
            "settings": [], "links": [], "branches": [{"name": "main", "isMain": True}], "new_code_period": None,
            "binding": None, "lastAnalysisDate": RECENT} | kw


def snapshot() -> Json:
    """A new copy on every call: tests change it."""
    return {
        "instance.json": {"host": "https://sq.internal:9000", "edition": "developer", "fetched_at": "2026-11-18T00:00:00+00:00",
                          "settings": [{"key": "sonar.core.id", "value": "x"}, {"key": "sonar.a", "value": "1"},
                                       {"key": "sonar.core.serverBaseURL", "value": "https://sq.acme.example"}, {"key": "sonar.auth.github.enabled", "value": "true"},
                                       {"key": "sonar.global.exclusions", "values": ["**/gen/**"]},
                                       {"key": "sonar.multi-quality-mode.enabled", "value": "true"}],
                          "secured_set": ["sonar.x.secured"], "new_code_period": {"type": "PREVIOUS_VERSION"}, "plugins": [{"key": "acme"}],
                          "webhooks": [{"name": "ci", "url": "https://u:pw@ci.acme.example/hook?t=x", "hasSecret": True}]},
        "permissions.json": {"defaults": [{"qualifier": "TRK", "templateId": "t1"}], "templates": [
            {"id": "t1", "name": "Default template", "groups": [{"name": "Admins", "permissions": ["admin", "user"]}], "users": []}],
            "global": {"groups": [{"name": "sonar-admins", "permissions": ["admin", "gateadmin"]}], "users": [{"login": "bob", "permissions": ["provisioning"]}]}},
        "quality_gates.json": [{"name": "Sonar way", "isBuiltIn": True, "conditions": []},
                               {"name": "Strict Gate", "isDefault": False, "conditions": [{"metric": "coverage", "op": "LT", "error": "80"}], "groups": [{"name": "Leads"}], "users": []}],
        "quality_profiles.json": [
            {"key": "p0", "name": "Sonar way", "language": "java", "isBuiltIn": True, "isDefault": True,
             "active_rules": {r: active() for r in ("java:S1", "java:S2", "java:S3", "java:S4")}},
            {"key": "p1", "name": "My Java", "language": "java", "isBuiltIn": False, "isDefault": False, "parentKey": "p0", "parentName": "Sonar way",
             "groups": [{"name": "Java Leads"}], "active_rules": {
                 "java:S1": active("INHERITED"),
                 "java:S2": active("OVERRIDES", severity="BLOCKER"),
                 "java:S3": active("OVERRIDES", params={"max": "9", "fmt": "x"}),
                 "java:S9": active(),
                 "acme:custom": active(severity="MINOR", default_severity="MINOR")}},
            {"key": "p4", "name": "My Child", "language": "java", "isBuiltIn": False, "isDefault": False, "parentKey": "p1", "parentName": "My Java"}],
        "applications.json": [{"key": "app", "name": "App", "projects": [{"key": "org:one"}], "branches": [{"name": "main", "isMain": True}, {"name": "rc", "isMain": False}]}],
        "alm.json": {"github": [{"key": "gh", "url": "u", "appId": "1", "clientId": "c"}], "gitlab": [{"key": "gl"}]},
        "projects.json": [
            proj("org:one", quality_gate={"name": "Strict Gate", "default": False}, tags=["x", "y", "sof-s1"],
                 quality_profiles=[{"language": "java", "name": "My Java", "isDefault": False}]),
            proj("org:two", tags=["x"], users=[{"login": "ci", "permissions": ["scan", "user", "codeviewer"]}, {"login": "Bob.X", "permissions": ["user"]}],
                 settings=[{"key": "sonar.exclusions", "values": ["**/gen/**", "**/*.min.js"]},
                           {"key": "sonar.issue.ignore.multicriteria", "fieldValues": [{"ruleKey": "java:S1", "resourceKey": "**/old/**"}]}],
                 webhooks=[{"name": "jira", "url": "https://jira.acme.example/x"}],
                 branch_new_code_periods=[{"projectKey": "org:two", "branchKey": "release", "type": "NUMBER_OF_DAYS", "value": "30"},
                                          {"projectKey": "org:two", "branchKey": "main", "type": "NUMBER_OF_DAYS", "value": "14"}]),
            proj("org:old", lastAnalysisDate="2025-01-01T00:00:00+0000"),
            proj("org:never", lastAnalysisDate=None),
            proj("org:nosvc", tags=["x"], links=[{"id": "L1", "name": "Homepage", "type": "homepage", "url": "https://h"},
                                                 {"id": "L2", "name": "SCM_dev", "type": "scm_dev", "url": "https://s"},
                                                 {"id": "L3", "name": "Runbook", "type": "custom", "url": "https://r"}]),
            proj("FOO_dup"),
            proj("FOO:dup"),
            proj("lonely", groups=[{"name": "Admins", "permissions": ["admin", "user"]}], visibility="public", tags=["x"],
                 branches=[{"name": "master", "isMain": True}], binding={"alm": "github", "key": "gh", "repository": "o/r", "monorepo": False}),
        ],
    }


def properties() -> Json:
    """Project key => what the GitHub match found (sonar-iac-bootstrap transform-match)."""
    return {"org:one": {"sof_code": "S1", "service_id": "42", "suggested_binding": "org/one"}, "org:two": {"service_id": "42"},
            "org:old": {"service_id": "42"}, "org:nosvc": {"sof_code": "S9"},
            "FOO_dup": {"service_id": "42", "repo": "org:dup", "conflict": "repository org:dup also matched by FOO:dup"},
            "FOO:dup": {"service_id": "42", "repo": "org:dup", "conflict": "repository org:dup also matched by FOO_dup"}}


def generate(snap: Json, props: Json | None = None, **settings: Any) -> tuple[Report, Json, dict[str, Json]]:
    """Run the generator on a snapshot with the default settings and `settings` over them:
    (the report, the platform data, model path => data)."""
    result = Generator(Snapshot(snap), dataclasses.replace(Settings(), **settings), props).run()
    return result.report, result.tfvars, result.model
