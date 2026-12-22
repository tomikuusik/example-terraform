output "gate_exceptions" {
  description = "Projects that have another gate until a day: project, gate, until (YYYY-MM-DD), why."
  value       = local.gate_exceptions
}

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
  value       = local.gates

  precondition {
    condition     = length(local.wrong_likes) == 0
    error_message = "like names a gate of the data that has all its conditions itself: ${join(", ", local.wrong_likes)}."
  }
  precondition {
    condition     = alltrue([for names in values(local.unknown_attributes) : length(names) == 0])
    error_message = "Unknown attributes in platform/: ${join("; ", [for object, names in local.unknown_attributes : "${object}: ${join(", ", names)}" if length(names) > 0])}."
  }
}

output "quality_profiles" {
  description = "Language => profile name => quality profile: parent or built_in_parent, is_default, editors, activate, deactivate."
  value       = local.quality_profiles

  precondition {
    condition     = length(local.wrong_parents) == 0
    error_message = "parent names a profile of the data, and built_in_parent one that is built in: ${join(", ", local.wrong_parents)}."
  }
}

output "secured_settings" {
  description = "Keys of the secured global settings; each environment supplies the values."
  value       = local.secured_settings
}

output "settings" {
  description = "Global setting key => one of value, values, field_values."
  value       = local.settings
}
