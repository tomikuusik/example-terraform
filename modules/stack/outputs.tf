# ⑦ OUTPUTS: for the environment root and for resources only one environment has (environments/<env>/*.tf).
output "projects_resolved" {
  description = "Final merged config per project (slugs, before name lookup)."
  value       = local.projects

  precondition {
    condition     = length(local.duplicate_keys) == 0
    error_message = "Duplicate project keys: ${jsonencode(local.duplicate_keys)}"
  }
  precondition {
    condition     = length(local.unknown_refs) == 0
    error_message = "Unknown references: ${join("; ", local.unknown_refs)}"
  }
  precondition {
    condition     = length(local.unknown_selectors) == 0
    error_message = "exclude_projects / project_overrides name keys no project file has: ${join(", ", local.unknown_selectors)}."
  }
}

output "instance" {
  description = "The instance data after this environment's overlay."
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

output "projects" {
  description = "Project key => key of the created project (carries the dependency)."
  value       = { for k, m in module.project : k => m.key }
}

output "quality_gate_names" {
  description = "Gate slug => gate name."
  value       = local.gate_names
}

output "quality_profile_names" {
  description = "\"<language>/<slug>\" => profile name."
  value       = local.profile_names
}

output "alm_keys" {
  description = "Keys bindings may name: the managed GitHub integrations, then the unmanaged ones."
  value       = concat(keys(sonarqube_alm_github.this), sort([for k, v in local.alm : k if !v.managed]))
}
