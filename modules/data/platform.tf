# Platform: conventions, instance settings and GitHub integrations (platform/*.tf), after this
# environment's overlay: maps merge key by key (a null value removes the key), lists and scalars
# replace. Conventions are never overlaid.
module "platform" {
  source = "../../platform"
}

locals {
  # platform/*.tf is untyped HCL: the defaults of its optional fields are applied here.
  conventions = merge({ project_key_pattern = "^\\S+$" }, module.platform.conventions)
  base        = merge({ settings = {}, multi_settings = {}, field_settings = {}, secured_settings = [], new_code_period = null }, module.platform.instance)
  ov          = var.overlay.instance
  instance = {
    settings         = { for k, v in merge(local.base.settings, local.ov.settings) : k => v if v != null }
    multi_settings   = { for k, v in merge(local.base.multi_settings, local.ov.multi_settings) : k => v if v != null }
    field_settings   = { for k, v in merge(local.base.field_settings, local.ov.field_settings) : k => v if v != null }
    secured_settings = local.ov.secured_settings != null ? local.ov.secured_settings : local.base.secured_settings
    new_code_period  = local.ov.new_code_period != null ? local.ov.new_code_period : local.base.new_code_period
  }
  alm = {
    for k, v in merge(module.platform.alm, var.overlay.alm) :
    k => merge({ managed = true, url = null, app_id = null, client_id = null }, v) if v != null
  }
}

output "conventions" {
  description = "Permission sets, standard groups and tags, project key pattern."
  value       = local.conventions

  precondition {
    # SonarQube 26.11 also lists architectureadmin, but its permissions API never grants it.
    condition     = alltrue([for p in flatten(values(local.conventions.permission_sets)) : contains(["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"], p)])
    error_message = "permission_sets may only use admin, codeviewer, issueadmin, scan, securityhotspotadmin, user."
  }
  precondition {
    condition     = alltrue([for set in values(local.conventions.standard_groups) : contains(keys(local.conventions.permission_sets), set)])
    error_message = "standard_groups must name permission sets from permission_sets."
  }
}

output "instance" {
  description = "Global settings, secured setting keys and new-code period, after the overlay."
  value       = local.instance

  precondition {
    condition     = alltrue([for k in concat(keys(local.instance.settings), keys(local.instance.multi_settings), keys(local.instance.field_settings)) : can(regex("^(sonar|provisioning)\\.", k))])
    error_message = "Global setting keys must start with sonar. or provisioning."
  }
  precondition {
    # api/settings/set (the provider) refuses it: "use the API v2".
    condition     = !contains(keys(local.instance.settings), "sonar.multi-quality-mode.enabled")
    error_message = "sonar.multi-quality-mode.enabled (MQR mode) can only be set through API v2: set it in the UI."
  }
  precondition {
    condition     = alltrue([for k in local.instance.secured_settings : endswith(k, ".secured")])
    error_message = "secured_settings lists keys ending in .secured."
  }
}

output "alm" {
  description = "GitHub integration key => { managed, url, app_id, client_id }, after the overlay."
  value       = local.alm

  precondition {
    condition     = alltrue([for v in local.alm : v.managed ? v.url != null && v.app_id != null && v.client_id != null : v.url == null && v.app_id == null && v.client_id == null])
    error_message = "A GitHub integration has url, app_id and client_id, or only managed = false."
  }
}
