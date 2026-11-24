output "projects_resolved" {
  description = "Final merged config per project, the extra project and the override included."
  value       = module.stack.projects_resolved
}

output "standard_groups" {
  description = "The standard groups after the overlay: the platform data's plus example-auditors."
  value       = module.defaults.conventions.standard_groups
}
