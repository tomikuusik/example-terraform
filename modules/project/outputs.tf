output "key" {
  description = "Project key of the created project."
  value       = sonarqube_project.this.project
}

output "resolved" {
  description = "What the conventions made of the inputs: tags, group and user permissions."
  value = {
    tags              = local.tags
    group_roles       = local.group_roles
    group_permissions = local.group_permissions
    user_permissions  = local.user_permissions
  }
}
