output "team_projects" {
  description = "The keys of the projects that the folders teams/<team>/<project> build."
  value       = local.team_projects

  precondition {
    condition     = length(setintersection(local.team_projects, keys(local.projects))) == 0
    error_message = "A project is in teams/<team>/data or has a folder teams/<team>/<project>, not both: ${join(", ", setintersection(local.team_projects, keys(local.projects)))}."
  }
  precondition {
    condition     = length(distinct(local.team_projects)) == length(local.team_projects)
    error_message = "Two project folders have the same key: ${join(", ", local.team_projects)}."
  }
}
