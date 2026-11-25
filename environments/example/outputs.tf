output "projects_resolved" {
  description = "Final merged config per project, the extra project and the override included."
  value       = module.stack.projects_resolved
}
