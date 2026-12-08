output "projects_resolved" {
  description = "Project key => what the conventions made of it (tags, permissions)."
  value       = module.team_demo.resolved
}
