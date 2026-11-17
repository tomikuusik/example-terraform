output "key" {
  description = "Project key - reference this (not the literal string) from custom_*.tf files."
  value       = sonarqube_project.this.project
}

output "group_permissions" {
  description = "Effective group => permissions on this project (after exclude_standard_groups)."
  value       = { for g, p in sonarqube_permissions.groups : g => p.permissions }
}
