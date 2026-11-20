output "projects_resolved" {
  description = "Final merged config per project."
  value       = module.project_factory.resolved
}
