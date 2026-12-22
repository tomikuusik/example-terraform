"""A fake SonarQube: a Sonar whose get() answers from a table of routes, with fake data only."""

from collections.abc import Callable
from typing import Any

import requests

from sonar_iac_bootstrap.sonar import Json, Sonar


def fail(status: int, text: str = "") -> requests.HTTPError:
    response = requests.Response()
    response.status_code = status
    response._content = text.encode()
    return requests.HTTPError(response=response)


class FakeApi(Sonar):
    def __init__(self, routes: dict[str, Any]) -> None:
        self.host = "http://fake"
        self.routes = routes
        self.requested: list[str] = []

    def get(self, path: str, **params: Any) -> Json:
        self.requested.append(path)
        answer = self.routes[path]
        answer = answer(**params) if callable(answer) else answer
        if isinstance(answer, Exception):
            raise answer
        data: Json = answer
        return data


PROJECTS: dict[str, Json] = {
    "acme:billing": {"name": "Billing", "visibility": "public", "tags": ["java", "team-alpha"], "gate": "Strict", "profile": "Team Java", "repo": "acme/billing"},
    "acme:ledger": {"name": "Ledger", "tags": [], "gate": "Sonar way", "profile": "Sonar way", "repo": None},
    "a:b": {"name": "AB", "tags": [], "gate": "Sonar way", "profile": "Sonar way", "repo": None},
    "a_b": {"name": "A_B", "tags": [], "gate": "Sonar way", "profile": "Sonar way", "repo": None},
}


def project_route(field: str) -> Callable[..., Json]:
    def route(**params: Any) -> Json:
        data = PROJECTS[params.get("project") or params["component"]]
        if field == "show":
            return {"component": {"key": params["component"], "name": data["name"], "visibility": data.get("visibility", "private"), "tags": data["tags"]}}
        if field == "gate":
            return {"qualityGate": {"name": data["gate"], "default": data["gate"] == "Sonar way"}}
        return {"profiles": [{"key": "k", "name": data["profile"], "language": "java", "isDefault": data["profile"] == "Sonar way",
                              "isBuiltIn": data["profile"] == "Sonar way"}]}
    return route


def binding(**params: Any) -> Json | Exception:
    repo = PROJECTS[params["project"]]["repo"]
    return {"alm": "github", "key": "gh", "repository": repo, "monorepo": True} if repo else fail(404, "Project is not bound to any DevOps platform")


def profiles(**params: Any) -> Json:
    if "project" in params:
        return project_route("profiles")(**params)
    return {"profiles": [
        {"key": "p-way", "name": "Sonar way", "language": "java", "isBuiltIn": True, "isDefault": True},
        {"key": "p-team", "name": "Team Java", "language": "java", "isBuiltIn": False, "isDefault": False, "parentKey": "p-way", "parentName": "Sonar way"}]}


def active(profile: str, severity: str, inherit: str = "NONE", **params: str) -> Json:
    return {"qProfile": profile, "severity": severity, "inherit": inherit, "params": [{"key": k, "value": v} for k, v in params.items()]}


def rules_search(**params: Any) -> Json:
    """Team Java (key p-team) activates S100 (overridden; its activation comes only from rules/show) and inherits S200
    of Sonar way (key p-way), which also has S101."""
    rule = {"java:S100": {"key": "java:S100", "severity": "MINOR", "params": [{"key": "format", "defaultValue": "a"}]},
            "java:S101": {"key": "java:S101", "severity": "MINOR", "params": []},
            "java:S200": {"key": "java:S200", "severity": "MINOR", "params": []}}
    if params["qprofile"] == "p-way":
        return {"rules": [rule["java:S101"], rule["java:S200"]], "paging": {"total": 2},
                "actives": {"java:S101": [active("p-way", "MINOR")], "java:S200": [active("p-way", "MINOR")]}}
    return {"rules": [rule["java:S100"], rule["java:S200"]], "paging": {"total": 2},
            "actives": {"java:S200": [active("p-team", "MINOR", "INHERITED")]}}


def instance(portfolios: bool = False) -> FakeApi:
    return FakeApi({
        "rules/search": rules_search,
        "rules/show": {"actives": [active("p-team", "MAJOR", format="x")]},
        "projects/search": {"components": [{"key": k} for k in PROJECTS], "paging": {"total": len(PROJECTS)}},
        "components/show": project_route("show"),
        "qualitygates/get_by_project": project_route("gate"),
        "qualityprofiles/search": profiles,
        "alm_settings/get_binding": binding,
        "qualitygates/list": {"qualitygates": [{"name": "Sonar way", "isBuiltIn": True, "isDefault": True},
                                               {"name": "Strict", "isBuiltIn": False, "isDefault": False}]},
        "qualitygates/show": lambda **p: {"conditions": [] if p["name"] == "Sonar way" else [{"metric": "new_coverage", "op": "LT", "error": "80"}]},
        "qualityprofiles/search_groups": {"groups": [{"name": "g"}]},
        "qualityprofiles/search_users": {"users": []},
        "permissions/search_templates": {"defaultTemplates": [{"templateId": "t1", "qualifier": "TRK"}],
                                         "permissionTemplates": [{"id": "t1", "name": "Default template", "description": "d", "permissions": [{"key": "admin", "withProjectCreator": True}]},
                                                                 {"id": "t2", "name": "Acme", "projectKeyPattern": "acme:.*", "permissions": []}]},
        "permissions/template_groups": lambda **p: {"groups": [{"name": "sonar-users", "permissions": ["user", "codeviewer", "architectureadmin"]}, {"name": "Anyone", "permissions": ["user"]}]
                                                    if p["templateId"] == "t1" else [], "paging": {"total": 2}},
        "permissions/template_users": lambda **p: {"users": [{"login": "bob", "permissions": ["scan"]}] if p["templateId"] == "t1" else [], "paging": {"total": 1}},
        "settings/values": lambda **p: {"setSecuredSettings": ["sonar.x.secured"]} if "keys" in p else {"settings": [
            {"key": "sonar.a", "value": "1"}, {"key": "sonar.b", "values": ["x"]}, {"key": "sonar.c", "fieldValues": [{"k": "v"}]},
            {"key": "sonar.d", "value": "2", "inherited": True}, {"key": "sonar.core.id", "value": "id"}, {"key": "other.e", "value": "3"},
            {"key": "sonar.multi-quality-mode.enabled", "value": "true"}, {"key": "sonar.auth.saml.loginUrl", "value": "https://idp.example.com"}]},
        "settings/list_definitions": {"definitions": [{"key": "sonar.x.secured"}, {"key": "sonar.a"}]},
        "new_code_periods/show": {"type": "NUMBER_OF_DAYS", "value": "30"},
        "components/search": (lambda **p: {"components": [{"key": "pf" if p["qualifiers"] == "VW" else "app"}], "paging": {"total": 1}}) if portfolios else fail(400),
        "views/show": {"name": "P", "selectionMode": "MANUAL", "selectedProjects": [{"projectKey": "acme:billing"}], "subViews": [{"key": "sub", "name": "S", "qualifier": "VW"}]},
        "applications/show": {"application": {"name": "A", "projects": [{"key": "acme:billing"}]}},
    })
