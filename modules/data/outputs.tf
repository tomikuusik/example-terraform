output "projects" {
  description = "Project key => what its folders and files set, merged, with gate and profile names; plus its folder and source. modules/stack applies the conventions."
  value       = local.resolved_projects

  precondition {
    condition     = length(local.duplicate_keys) == 0
    error_message = "Project keys defined more than once: ${jsonencode(local.duplicate_keys)}"
  }
  precondition {
    condition     = length(local.duplicate_folder_files) == 0
    error_message = "Folder files defined more than once (in files or var.folders): ${jsonencode(local.duplicate_folder_files)}"
  }
  precondition {
    condition     = length(local.invalid_folder_files) == 0
    error_message = "Invalid folder files: ${join("; ", local.invalid_folder_files)}"
  }
  precondition {
    condition     = length(local.unknown_references) == 0
    error_message = "Unknown references: ${join("; ", local.unknown_references)}"
  }
  precondition {
    condition     = length(local.invalid_projects) == 0
    error_message = "Invalid project data: ${join("; ", local.invalid_projects)}"
  }
  precondition {
    condition     = length(local.unknown_selectors) == 0
    error_message = "exclude_projects / project_overrides name keys no project has: ${join(", ", local.unknown_selectors)}."
  }
}

output "quality" {
  description = "gates: slug => gate; profiles: \"<language>/<slug>\" => profile; profile_editors: \"<profile>|<group:|user:><name>\" => { profile, group, user }."
  value       = { gates = local.gates, profiles = local.profiles, profile_editors = local.profile_editors }

  precondition {
    # 0 = a built-in gate ("Sonar way") stays the default.
    condition     = length([for g in local.gates : g if try(g.is_default, false)]) <= 1
    error_message = "At most one quality gate may have is_default: true."
  }
}

output "views" {
  description = "applications / portfolios => key => view, from their files and from folders, without excluded projects."
  value       = local.views

  precondition {
    condition     = length(local.duplicate_view_keys) == 0
    error_message = "Application / portfolio keys defined more than once: ${join("; ", local.duplicate_view_keys)}"
  }
  precondition {
    condition     = length(local.view_keys_of_projects) == 0
    error_message = "Application / portfolio keys that are project keys (SonarQube keys are unique): ${join(", ", local.view_keys_of_projects)}"
  }
  precondition {
    condition     = length(local.nested_portfolios) == 0
    error_message = "Folder portfolios inside another folder portfolio: ${join(", ", local.nested_portfolios)}"
  }
}
