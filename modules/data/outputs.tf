output "gates" {
  description = "Gate slug => gate."
  value       = local.gates

  precondition {
    condition     = length(local.default_gates) <= 1
    error_message = "At most one quality gate may have is_default: true."
  }
}

output "profiles" {
  description = "\"<language>/<slug>\" => profile."
  value       = local.profiles
}

output "profile_editors" {
  description = "\"<profile>|<group:|user:><name>\" => { profile, group, user }."
  value       = local.profile_editors
}

output "rule_activations" {
  description = "\"<profile>|<rule>\" => { profile, rule, severity, params }: rules a profile activates or overrides."
  value       = local.rule_activations
}

output "rule_deactivations" {
  description = "\"<profile>|<rule>\" => { profile, rule }: parent rules a profile deactivates."
  value       = local.rule_deactivations
}

output "projects" {
  description = "Project key => what its files set, merged, with gate and profile names."
  value       = local.resolved

  precondition {
    condition     = length(local.duplicate_keys) == 0
    error_message = "Duplicate project keys: ${jsonencode(local.duplicate_keys)}"
  }
  precondition {
    condition     = length(local.unknown_refs) == 0
    error_message = "Unknown references: ${join("; ", local.unknown_refs)}"
  }
  precondition {
    condition     = length(local.invalid) == 0
    error_message = "Invalid project data: ${join("; ", local.invalid)}"
  }
  precondition {
    condition     = length(local.unknown_selectors) == 0
    error_message = "exclude_projects / project_overrides name keys no project file has: ${join(", ", local.unknown_selectors)}."
  }
}

output "applications" {
  description = "Application key => decoded file, without excluded projects."
  value       = local.views.applications
}

output "portfolios" {
  description = "Portfolio key => decoded file, without excluded projects."
  value       = local.views.portfolios
}
