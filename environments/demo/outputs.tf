output "projects_resolved" {
  description = "Final merged config per project (see `mise run show -- <KEY>`)."
  value       = module.project_factory.resolved
}

output "user_tokens" {
  description = "DEMO ONLY: generated user tokens (`tofu output -json user_tokens`)."
  value       = module.platform.user_tokens
  sensitive   = true
}
