# ⑦ OUTPUTS: for resources only one environment has (environments/<env>/*.tf). The resolved data
# itself is modules/data's.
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

output "alm_keys" {
  description = "Keys bindings may name: the managed GitHub integrations, then the unmanaged ones."
  value       = concat(keys(sonarqube_alm_github.this), sort([for k, v in var.data.alm : k if !v.managed]))
}
