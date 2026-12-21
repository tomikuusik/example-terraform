output "permission_templates" {
  description = "Template name => template ID."
  value       = { for name, template in sonarqube_permission_template.this : name => template.id }
}

output "portfolios" {
  description = "The keys of the managed portfolios."
  value       = keys(sonarqube_portfolio.this)
}

output "quality_gates" {
  description = "The names of the managed quality gates."
  value       = keys(sonarqube_qualitygate.this)
}

output "quality_profiles" {
  description = "<language>/<name> => profile key."
  value       = { for name, profile in sonarqube_qualityprofile.this : name => profile.key }
}

output "settings" {
  description = "The keys of the managed global settings, secured ones included."
  value       = concat(keys(sonarqube_setting.this), keys(sonarqube_secured_setting.this))
}
