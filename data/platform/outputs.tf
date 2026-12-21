output "new_code_period" {
  description = "The default new code definition: type and value; null: not managed."
  value       = local.new_code_period
}

output "permission_templates" {
  description = "Template name => permission template: description, project_key_pattern, default, groups (group => permissions)."
  value       = local.permission_templates
}

output "quality_gates" {
  description = "Gate name => quality gate: is_default, conditions (metric => op, threshold)."
  value       = local.quality_gates
}

output "quality_profiles" {
  description = "Language => profile name => quality profile: parent, is_default, editors, activate, deactivate."
  value       = local.quality_profiles
}

output "secured_settings" {
  description = "Keys of the secured global settings; each environment supplies the values."
  value       = local.secured_settings
}

output "settings" {
  description = "Global setting key => one of value, values, field_values."
  value       = local.settings
}
