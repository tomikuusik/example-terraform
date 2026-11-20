"""What the jdamata/sonarqube provider (v0.16.30) needs to import an existing object.
Formats checked against the provider source (resource_sonarqube_*.go)."""

from typing import Any

# Fallback when an existing object cannot be imported (no importer, or an ID the importer
# cannot parse): creating it against the existing object only (re)applies the same state.
IDEMPOTENT_CREATE = {
    "sonarqube_permissions",  # add_group / add_user: adding an existing permission is a no-op
    "sonarqube_qualityprofile_activate_rule",  # activate_rule updates an active rule in place
    "sonarqube_qualityprofile_deactivate_rule",
    "sonarqube_qualitygate_usergroup_association",
    "sonarqube_qualityprofile_usergroup_association",
    # "Set" calls: writing the current value again changes nothing.
    "sonarqube_setting",
    "sonarqube_secured_setting",
    "sonarqube_new_code_periods",
    "sonarqube_permission_template_default",
}
# Exist but have no importer: OpenTofu would try to create them and SonarQube refuses.
NO_IMPORTER = {"sonarqube_alm_github"}


def import_id(rtype: str, v: dict[str, Any], server_id: str | None = None) -> str | None:
    """Import ID for an object with attribute values v. server_id: the object's
    server-side ID where the provider needs one (template, profile, link). None = not importable."""
    match rtype:
        case "sonarqube_permissions":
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
        case "sonarqube_project":
            return f"{v['project']}?retrieve_badge_token=false"
        case "sonarqube_qualitygate":
            return v["name"]
        case "sonarqube_qualitygate_project_association":
            return f"{v['gatename']}/{v['projectkey']}"
        case "sonarqube_qualityprofile_project_association":
            return f"{v['quality_profile']}/{v['project']}/{v['language']}"
        case "sonarqube_plugin":
            return v["key"]
        case "sonarqube_setting" | "sonarqube_secured_setting":
            return None  # import fails on SonarQube 26.11 ("resource missing an identifier"); created instead
        case "sonarqube_application" | "sonarqube_portfolio":
            return v["key"]
        case "sonarqube_permission_template_default":
            return v["qualifier"]
        case "sonarqube_rule":
            return f"{v['template_key'].split(':', 1)[0]}:{v['custom_key']}"
        case "sonarqube_new_code_periods":
            return "/".join(["newCodePeriod", *[v[k] for k in ("project", "branch") if v.get(k)]])
        case "sonarqube_project_main_branch":
            return f"{v['project']}/{v['name']}"
        case "sonarqube_github_binding":
            return f"{v['project']}/{v['repository']}"
        case "sonarqube_project_links":
            return f"{server_id}/{v['project_key']}" if server_id else None
        case "sonarqube_permission_template" | "sonarqube_qualityprofile":
            return server_id
    return None
