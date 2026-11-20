output "projects" {
  description = "Project key => project key. Reference these from custom_*.tf so dependencies are tracked."
  value       = { for k, m in module.project : k => m.key }

  precondition {
    condition     = length(local.duplicate_keys) == 0
    error_message = "Duplicate project keys: ${jsonencode(local.duplicate_keys)}"
  }
  precondition {
    condition     = length(local.unknown_refs) == 0
    error_message = "Unknown references: ${join("; ", local.unknown_refs)}"
  }
}

output "resolved" {
  description = "Final merged config per project (slugs, before name lookup)."
  value       = local.projects
}

output "group_permissions" {
  description = "Project key => effective group => permissions."
  value       = { for k, m in module.project : k => m.group_permissions }
}

output "skipped_bindings" {
  description = "Projects whose binding was not applied because the edition has no bindings."
  value       = var.bindings_enabled ? [] : sort([for k, p in local.projects : k if p.binding != null])
}

output "unknown_selectors" {
  description = "Keys in exclude_projects / project_overrides that no project file has."
  value       = local.unknown_selectors
}
