output "projects_resolved" {
  description = "Final merged config per project (see `mise run show -- <KEY>`)."
  value       = module.project_factory.resolved
}
