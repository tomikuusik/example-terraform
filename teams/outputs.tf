output "applications" {
  description = "Application key => application: name, description, visibility, tags, projects (project keys)."
  value       = { for key, application in local.applications : key => application if !contains(local.other_applications, key) }

  precondition {
    condition     = alltrue([for names in values(local.unknown_attributes) : length(names) == 0])
    error_message = "Unknown attributes in teams/generated/: ${join("; ", [for object, names in local.unknown_attributes : "${object}: ${join(", ", names)}" if length(names) > 0])}."
  }
}

output "portfolios" {
  description = "Portfolio key => portfolio: the entries of generated/portfolios.json."
  value       = { for key, portfolio in local.portfolios : key => portfolio if !contains(local.other_portfolios, key) }
}

output "projects" {
  description = "Project key => project of every managed team, with its team and the tag team-<team>."
  value       = { for key, project in local.projects : key => project if !contains(local.other_projects, key) }

  precondition {
    condition     = local.folders == toset(keys(local.teams))
    error_message = "teams/teams.tf must register every team folder and nothing else. Not registered: ${join(", ", setsubtract(local.folders, keys(local.teams)))}. Without a folder: ${join(", ", setsubtract(keys(local.teams), local.folders))}."
  }
  precondition {
    condition     = length(local.duplicates) == 0
    error_message = "A project key belongs to one team folder: ${join("; ", local.duplicates)}."
  }
  precondition {
    condition     = length(local.unknown_project_attributes) == 0
    error_message = "Unknown project attributes: ${join("; ", local.unknown_project_attributes)}."
  }
  precondition {
    condition     = length(local.unknown_gates) == 0
    error_message = "gate names a quality gate of platform/: ${join("; ", local.unknown_gates)}."
  }
  precondition {
    condition     = length(setsubtract(keys(local.exceptions), keys(local.projects))) == 0
    error_message = "platform/gate_exceptions.json names projects of the data: ${join(", ", setsubtract(keys(local.exceptions), keys(local.projects)))}."
  }
  precondition {
    condition     = length(local.unknown_profiles) == 0
    error_message = "profiles names quality profiles of platform/: ${join("; ", local.unknown_profiles)}."
  }
  precondition {
    condition     = length(setsubtract(local.managed, keys(local.teams))) == 0
    error_message = "managed names teams of teams/teams.tf: ${join(", ", setsubtract(local.managed, keys(local.teams)))}."
  }
}

output "team_portfolios" {
  description = "Portfolio key team-<team> => one portfolio per team, selected by the team tag."
  value       = local.team_portfolios
}

output "teams" {
  description = "The team names: the folders that teams/teams.tf registers."
  value       = keys(local.teams)
}
