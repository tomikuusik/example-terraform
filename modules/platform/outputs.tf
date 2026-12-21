output "permission_templates" {
  description = "Template name => template ID."
  value       = { for name, template in sonarqube_permission_template.this : name => template.id }
}

output "quality_gates" {
  description = "The names of the managed quality gates."
  value       = keys(sonarqube_qualitygate.this)
}

output "quality_profiles" {
  description = "<language>/<name> => profile key."
  value       = { for name, profile in sonarqube_qualityprofile.this : name => profile.key }
}
