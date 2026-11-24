# ⑦ OUTPUTS: for resources only one environment has (environments/<env>/*.tf). The platform data
# itself is modules/defaults'.
output "projects_resolved" {
  description = "Project key => final config: the files' values with the conventions applied, as modules/project creates it."
  value       = local.resolved
}

output "projects" {
  description = "Project key => key of the created project (carries the dependency)."
  value       = { for k, m in module.project : k => m.key }
}

output "quality_gate_names" {
  description = "Gate slug => gate name."
  value       = { for slug, g in sonarqube_qualitygate.this : slug => g.name }
}

output "quality_profile_names" {
  description = "\"<language>/<slug>\" => profile name."
  value       = { for pk, p in sonarqube_qualityprofile.this : pk => p.name }
}
