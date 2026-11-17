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
