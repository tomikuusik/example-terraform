output "projects_resolved" {
  description = "Final merged config per project."
  value       = module.project_factory.resolved

  precondition {
    condition     = length(module.project_factory.unknown_selectors) == 0
    error_message = "exclude_projects / project_overrides name keys no project file has: ${join(", ", module.project_factory.unknown_selectors)}."
  }
}

output "instance" {
  description = "The instance data after this environment's overlay."
  value       = local.instance
}
