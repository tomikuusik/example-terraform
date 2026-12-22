"""A filter from the JSON of a plan to the moved and removed blocks that keep what the plan would destroy.

A resource that leaves its address is moved when the plan creates or imports the same object at another one. If not, it
is forgotten when the code no longer declares it. What the code still declares has left the data: its deletion is meant."""

import json
import re
from dataclasses import dataclass, field
from typing import IO

from sonar_iac_bootstrap.sonar import Json, log

# Resource type => the attributes that must be equal for a move: those that name the object, and those whose change makes
# the provider replace it. A project with settings is not moved either: the next apply would reset all its settings.
# Left out on purpose:
# - What modules/ ignores: the name of a project, the visibility of a portfolio, the parent and default flag of a profile.
# - The repository of a binding: a binding is replaced without a delete (destroy = false).
# - The rules of a quality profile, as a type: moved, they would be replaced, because their terraform_data is new.
#   Forgotten, they are applied again with the same values.
IDENTITY = {
    "sonarqube_alm_github": ("key", "url", "app_id", "client_id", "client_secret", "private_key"),
    "sonarqube_application": ("key",),
    "sonarqube_github_binding": ("project",),
    "sonarqube_new_code_periods": ("project", "branch"),
    "sonarqube_permission_template": ("name",),
    "sonarqube_permission_template_default": ("qualifier",),
    "sonarqube_permissions": ("group_name", "login_name", "special_group_name", "project_key", "template_id", "template_name"),
    "sonarqube_portfolio": ("key",),
    "sonarqube_project": ("project", "setting"),
    "sonarqube_project_links": ("project_key", "name", "url"),
    "sonarqube_qualitygate": ("name", "copy_from"),
    "sonarqube_qualitygate_project_association": ("projectkey", "gatename"),
    "sonarqube_qualityprofile": ("language", "name"),
    "sonarqube_qualityprofile_project_association": ("project", "language", "quality_profile"),
    "sonarqube_qualityprofile_usergroup_association": ("profile_name", "language", "group_name", "login_name"),
    "sonarqube_secured_setting": ("key", "component"),
    "sonarqube_setting": ("key",),
    "sonarqube_webhook": ("project", "name", "url", "secret"),
}
INSTANCE_KEY = re.compile(r'\[(?:"(?:[^"\\]|\\.)*"|\d+)\]')


@dataclass
class Blocks:
    moved: dict[str, str] = field(default_factory=dict)  # old address => new address
    removed: set[str] = field(default_factory=set)  # addresses without instance keys: a removed block takes no others
    destroyed: list[str] = field(default_factory=list)

    def hcl(self) -> str:
        return "\n".join([f"moved {{\n  from = {old}\n  to   = {new}\n}}\n" for old, new in self.moved.items()]
                         + [f"removed {{\n  from = {address}\n\n  lifecycle {{\n    destroy = false\n  }}\n}}\n" for address in sorted(self.removed)])


def identity(resource: Json, side: str) -> tuple[str, ...] | None:
    """What two resources of the same object share; None for a type without an identity, or a value the plan does not know."""
    names, change = IDENTITY.get(resource["type"]), resource["change"]
    if names is None or any(change.get("after_unknown", {}).get(name) for name in names):
        return None
    values = change[side]
    return resource["type"], resource["provider_name"], *(json.dumps(values.get(name) or None) for name in names)


def declared(module: Json, prefix: str = "") -> set[str]:
    """The address of every resource of the code, without instance keys."""
    found = {prefix + resource["address"] for resource in module.get("resources", [])}
    return found.union(*(declared(call["module"], f"{prefix}module.{name}.") for name, call in module.get("module_calls", {}).items()))


def blocks(plan: Json) -> Blocks:
    changes = [resource for resource in plan["resource_changes"] if resource["mode"] == "managed"]
    new = {identity(resource, "after"): resource["address"] for resource in changes
           if resource["change"]["actions"] == ["create"] or resource["change"].get("importing")}
    new.pop(None, None)
    code = declared(plan["configuration"]["root_module"])
    result = Blocks()
    for resource in changes:
        address, actions = resource["address"], resource["change"]["actions"]
        if actions in (["delete"], ["forget"]) and (to := new.pop(identity(resource, "before"), None)):
            result.moved[address] = to
        elif actions == ["delete"] and (plain := INSTANCE_KEY.sub("", address)) not in code:
            result.removed.add(plain)
        elif "delete" in actions:
            result.destroyed.append(address)
    return result


def main(source: IO[str], target: IO[str]) -> int:
    try:
        plan = json.load(source)
    except json.JSONDecodeError:
        plan = {}
    if "resource_changes" not in plan or plan.get("errored"):
        raise SystemExit("moves reads the JSON of a complete plan: tofu show -json plan.tfplan | sonar-iac-bootstrap moves")
    found = blocks(plan)
    target.write(found.hcl())
    log(f"{len(found.moved)} moved blocks, {len(found.removed)} removed blocks, {len(found.destroyed)} objects still destroyed")
    for address in found.destroyed:
        log(f"  destroyed: {address}")
    return 0
