# ⑦ OUTPUTS: for resources only one environment has (environments/<env>/*.tf). The platform data
# itself is modules/platform's.
output "projects_resolved" {
  description = "Project key => final config, standard groups and tags included (slugs, before name lookup)."
  value       = local.projects
}

output "projects" {
  description = "Project key => key of the created project (carries the dependency)."
  value       = { for k, m in module.project : k => m.key }
}

output "quality_gate_names" {
  description = "Gate slug => gate name."
  value       = local.gate_names
}

output "quality_profile_names" {
  description = "\"<language>/<slug>\" => profile name."
  value       = local.profile_names
}
