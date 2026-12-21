output "applications" {
  description = "Application key => application: name, description, visibility, tags, projects (project keys)."
  value       = local.applications
}

output "portfolios" {
  description = "Portfolio key => portfolio: the entries of generated/portfolios.json."
  value       = local.portfolios
}

output "projects" {
  description = "Project key => project of every team, with its team and the tag team-<team>."
  value       = local.projects

  precondition {
    condition     = local.folders == toset(keys(local.teams))
    error_message = "teams.tf must register every team folder and nothing else. Not registered: ${join(", ", setsubtract(local.folders, keys(local.teams)))}. Without a folder: ${join(", ", setsubtract(keys(local.teams), local.folders))}."
  }
  precondition {
    condition     = length(local.duplicates) == 0
    error_message = "A project key belongs to one team folder: ${join("; ", local.duplicates)}."
  }
  precondition {
    condition     = length(local.unknown_gates) == 0
    error_message = "gate names a quality gate of data/platform/generated/quality_gates.json: ${join("; ", local.unknown_gates)}."
  }
  precondition {
    condition     = length(local.unknown_profiles) == 0
    error_message = "profiles names quality profiles of data/platform/generated/quality_profiles.json: ${join("; ", local.unknown_profiles)}."
  }
}

output "team_portfolios" {
  description = "Portfolio key team-<team> => one portfolio per team, selected by the team tag."
  value       = local.team_portfolios
}

output "teams" {
  description = "The team names: the folders teams.tf registers."
  value       = keys(local.teams)
}
