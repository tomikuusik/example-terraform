"""The resource kinds the data files produce, in one registry: for each kind where its instances are (the address in
its module and the for_each keys), whether an instance exists in the snapshot, and the ID the jdamata/sonarqube
provider (v0.16.30) imports it by. generate-imports reads nothing else about a resource.

A new kind is one Kind in KINDS, next to the kinds of its scope, plus the resource in its module. The order of KINDS
is the order of imports.tf. ID formats checked against the provider source (resource_sonarqube_*.go).
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import Enum
from pathlib import PurePosixPath
from typing import Any

from sonar_iac.common import Json
from sonar_iac.hcl import string
from sonar_iac_bootstrap.lib.snapshot import Snapshot, project_period

Instances = Iterable[tuple[str, Json]]  # (what follows the resource name in the address: "", "[0]" or ["key"]; attribute values)
Found = tuple[bool, str | None]  # (exists, the server-side ID where the provider needs one)


class Scope(Enum):
    """The module a kind's resources are in: modules/platform, or one object's module of a data folder."""
    PLATFORM = "platform"
    GATE = "quality_gates"
    PROFILE = "quality_profiles"
    PROJECT = "projects"
    APPLICATION = "applications"
    PORTFOLIO = "portfolios"


def idx(key: str) -> str:
    return "[" + string(key) + "]"


@dataclass(frozen=True)
class Item:
    """A gate, profile, application or portfolio of the model."""
    path: str
    data: Json

    @property
    def stem(self) -> str:
        return PurePosixPath(self.path).stem


@dataclass(frozen=True)
class ProjectItem:
    """A project of the model with its team's values under its own, and the names its gate and profile slugs stand for."""
    layers: list[Json]  # the team's values, then the project's
    platform: Json
    gate_names: dict[str, str]
    profile_names: dict[tuple[str, str], str]

    @property
    def key(self) -> str:
        return str(self.layers[-1]["key"])

    def last(self, attr: str) -> Any:
        return next((x[attr] for x in reversed(self.layers) if attr in x), None)

    def merged(self, attr: str) -> Json:
        return {k: v for x in self.layers for k, v in (x.get(attr) or {}).items()}

    def granted(self, set_name: str) -> set[str]:
        """Like modules/project: not granted where SonarQube does not list them (codeviewer + user on a public
        project, architectureadmin anywhere); a grant of only those is left out."""
        implicit = ({"codeviewer", "user"} if self.last("visibility") == "public" else set()) | {"architectureadmin"}
        return set((self.platform.get("permission_sets") or {}).get(set_name, [])) - implicit

    def groups(self) -> list[str]:
        excluded = {g for x in self.layers for g in x.get("exclude_standard_groups") or []}
        roles = {**(self.platform.get("standard_groups") or {}), **self.merged("group_roles")}
        return [g for g, set_name in roles.items() if g not in excluded and self.granted(set_name)]


@dataclass(frozen=True)
class Kind:
    type: str  # the provider's resource type
    scope: Scope
    name: str  # the resource's name in its module
    instances: Callable[[Any], Instances]  # from the scope's object: the platform data, an Item or a ProjectItem
    exists: Callable[[Snapshot, Json], Found]
    import_id: Callable[[Json, str | None], str | None]  # None: not importable
    # When an existing object can't be imported (no importer, or an ID the importer can't parse): creating it against
    # the existing object only (re)applies the same state. Without it, such an object is a conflict.
    idempotent_create: bool = False
    importer: bool = True  # False: it exists but has no importer: OpenTofu would try to create it and SonarQube refuses


def always(_snap: Snapshot, _v: Json) -> Found:
    return True, None  # re-applying is harmless whether or not it exists


def no_id(_v: Json, _server_id: str | None) -> str | None:
    return None


def server_id(_v: Json, sid: str | None) -> str | None:
    return sid


def project_of(snap: Snapshot, v: Json) -> Json | None:
    return snap.projects.get(v.get("project") or v.get("project_key") or v.get("projectkey") or "")


def permissions_id(v: Json, _sid: str | None) -> str | None:
    principal = v.get("group_name") or v.get("login_name") or v.get("special_group_name") or ""
    if v.get("project_key"):
        scope = "p_" + v["project_key"]
    elif v.get("template_name"):
        scope = "tn_" + v["template_name"]
    else:
        scope = ""
    full = f"{principal}:{scope}" if scope else principal
    # The importer splits on ':' - keys like org:repo cannot be expressed. A login with
    # upper case is not found back (SonarQube 26.11: "resource missing an identifier").
    return None if full.count(":") > 1 or v.get("login_name", "").lower() != v.get("login_name", "") else full


def template_exists(snap: Snapshot, v: Json) -> Found:
    tid = snap.templates.get(v["name"])
    return tid is not None, tid


def profile_exists(snap: Snapshot, v: Json) -> Found:
    key = snap.profiles.get((v["name"], v["language"]))
    return key is not None, key


def period_exists(snap: Snapshot, v: Json) -> Found:
    p = project_of(snap, v)
    return (p is not None and project_period(p) is not None) if v.get("project") else True, None


def gate_association_exists(snap: Snapshot, v: Json) -> Found:
    p = project_of(snap, v)
    return p is not None and p["quality_gate"]["name"] == v["gatename"] and not p["quality_gate"].get("default"), None


def profile_association_exists(snap: Snapshot, v: Json) -> Found:
    p = project_of(snap, v)
    return p is not None and any(x["name"] == v["quality_profile"] and x["language"] == v["language"] for x in p["quality_profiles"]), None


def link_exists(snap: Snapshot, v: Json) -> Found:
    link = next((x for x in (project_of(snap, v) or {}).get("links", []) if x.get("name") == v["name"]), None)
    return link is not None, link and link["id"]


def branch_exists(snap: Snapshot, v: Json) -> Found:
    p = project_of(snap, v)
    return p is not None and any(b["name"] == v["name"] for b in p["branches"]), None


def binding_exists(snap: Snapshot, v: Json) -> Found:
    p = project_of(snap, v)
    return p is not None and p.get("binding") is not None, None


def template(platform: Json) -> str:
    return str(platform.get("permission_template_name", "Default template"))


def editors(profile: Item) -> Instances:
    for kind, attr in (("groups", "group_name"), ("users", "login_name")):
        for x in (profile.data.get("editors") or {}).get(kind) or []:
            yield idx(f"{kind[:-1]}:{x}"), {"profile_name": profile.data["name"], attr: x}


P, G, Q, T = Scope.PLATFORM, Scope.GATE, Scope.PROFILE, Scope.PROJECT


def setting(name: str, variable: str) -> Kind:
    """A global setting of one value kind; its import fails on SonarQube 26.11 ("resource missing an identifier")."""
    return Kind("sonarqube_setting", P, name, lambda p: [(idx(k), {"key": k}) for k in p.get(variable) or {}],
                lambda snap, v: (v["key"] in snap.settings, None), no_id, idempotent_create=True)


def permissions(scope: Scope, name: str, instances: Callable[[Any], Instances]) -> Kind:
    """Grants to one group or user: adding an existing permission is a no-op."""
    return Kind("sonarqube_permissions", scope, name, instances, always, permissions_id, idempotent_create=True)


def period(scope: Scope, name: str, instances: Callable[[Any], Instances]) -> Kind:
    return Kind("sonarqube_new_code_periods", scope, name, instances, period_exists,
                lambda v, _: "/".join(["newCodePeriod", *[v[k] for k in ("project", "branch") if v.get(k)]]), idempotent_create=True)


KINDS: list[Kind] = [
    Kind("sonarqube_permission_template", P, "default", lambda p: [("", {"name": template(p)})], template_exists, server_id),
    Kind("sonarqube_permission_template_default", P, "projects", lambda p: [("", {"qualifier": "TRK"})], always, lambda v, _: v["qualifier"],
         idempotent_create=True),
    permissions(P, "template", lambda p: [(idx(g), {"template_name": template(p), "group_name": g}) for g in p.get("standard_groups") or {}]),

    Kind("sonarqube_qualitygate", G, "this", lambda g: [("", {"name": g.data["name"]})],
         lambda snap, v: (v["name"] in snap.gates, None), lambda v, _: v["name"]),

    Kind("sonarqube_qualityprofile", Q, "this", lambda q: [("", {"name": q.data["name"], "language": q.data["language"]})], profile_exists, server_id),
    Kind("sonarqube_qualityprofile_usergroup_association", Q, "this", editors, always, no_id, idempotent_create=True),
    # activate_rule updates an active rule in place
    Kind("sonarqube_qualityprofile_activate_rule", Q, "this",
         lambda q: [(idx(rule), {"rule": rule}) for rule in (q.data.get("rules") or {}).get("activate") or {}], always, no_id, idempotent_create=True),
    # no importer; deactivating an inactive rule changes nothing
    Kind("sonarqube_qualityprofile_deactivate_rule", Q, "this",
         lambda q: [(idx(rule), {"rule": rule}) for rule in (q.data.get("rules") or {}).get("deactivate") or []], always, no_id, idempotent_create=True),

    setting("this", "settings"),
    setting("multi", "multi_settings"),
    setting("fields", "field_settings"),
    Kind("sonarqube_secured_setting", P, "this", lambda p: [(idx(k), {"key": k}) for k in p.get("secured_setting_keys") or []],
         lambda snap, v: (v["key"] in snap.secured, None), no_id, idempotent_create=True),
    period(P, "instance", lambda p: [("[0]", dict(p["new_code_period"]))] if p.get("new_code_period") else []),
    Kind("sonarqube_alm_github", P, "this", lambda p: [(idx(k), {"key": k}) for k, v in (p.get("alm") or {}).items() if v.get("managed", True)],
         lambda snap, v: (v["key"] in snap.alm, None), no_id, importer=False),

    Kind("sonarqube_project", T, "this", lambda t: [("", {"project": t.key})],
         lambda snap, v: (v["project"] in snap.projects, None), lambda v, _: f"{v['project']}?retrieve_badge_token=false"),
    Kind("sonarqube_qualitygate_project_association", T, "this",
         lambda t: [("[0]", {"projectkey": t.key, "gatename": t.gate_names.get(gate, gate)})] if (gate := t.last("quality_gate")) else [],
         gate_association_exists, lambda v, _: f"{v['gatename']}/{v['projectkey']}"),
    Kind("sonarqube_qualityprofile_project_association", T, "this",
         lambda t: [(idx(lang), {"project": t.key, "language": lang, "quality_profile": t.profile_names.get((lang, slug), slug)})
                    for lang, slug in t.merged("quality_profiles").items()],
         profile_association_exists, lambda v, _: f"{v['quality_profile']}/{v['project']}/{v['language']}"),
    permissions(T, "groups", lambda t: [(idx(g), {"project_key": t.key, "group_name": g}) for g in t.groups()]),
    permissions(T, "users", lambda t: [(idx(u), {"project_key": t.key, "login_name": u}) for u, set_name in t.merged("user_roles").items() if t.granted(set_name)]),
    Kind("sonarqube_project_links", T, "this", lambda t: [(idx(name), {"project_key": t.key, "name": name}) for name in t.merged("links")],
         link_exists, lambda v, sid: f"{sid}/{v['project_key']}" if sid else None),
    Kind("sonarqube_project_main_branch", T, "this", lambda t: [("[0]", {"project": t.key, "name": branch})] if (branch := t.last("main_branch")) else [],
         branch_exists, lambda v, _: f"{v['project']}/{v['name']}"),
    period(T, "this", lambda t: [("[0]", {"project": t.key, **ncp})] if (ncp := t.last("new_code_period")) else []),
    Kind("sonarqube_github_binding", T, "this", lambda t: [("[0]", {"project": t.key, "repository": b["repository"]})] if (b := t.last("binding")) else [],
         binding_exists, lambda v, _: f"{v['project']}/{v['repository']}"),

    Kind("sonarqube_application", Scope.APPLICATION, "this", lambda a: [("", {"key": a.stem})],
         lambda snap, v: (v["key"] in snap.views, None), lambda v, _: v["key"]),
    Kind("sonarqube_portfolio", Scope.PORTFOLIO, "this", lambda a: [("", {"key": a.stem})],
         lambda snap, v: (v["key"] in snap.views, None), lambda v, _: v["key"]),
]
BY_TYPE: dict[str, Kind] = {k.type: k for k in reversed(KINDS)}  # kinds of one type share exists and import_id


def import_id(rtype: str, v: Json, sid: str | None = None) -> str | None:
    """Import ID for an object of a resource type with attribute values v. sid: the object's server-side ID where
    the provider needs one (template, profile, link). None = not importable (or a type the registry lacks)."""
    return BY_TYPE[rtype].import_id(v, sid) if rtype in BY_TYPE else None
