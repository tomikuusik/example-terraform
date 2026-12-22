module "platform_data" {
  source = "../platform"
}

locals {
  folders = toset([for file in fileset("${path.module}/../../teams", "*/data/outputs.tf") : split("/", file)[0] if !startswith(file, "_")])

  projects = merge([
    for team, projects in local.teams : {
      for key, project in projects : key => merge(project, {
        team = team
        tags = sort(distinct(concat(project.tags, ["team-${team}"])))
      })
    }
  ]...)

  placements = flatten([
    for team, projects in local.teams : [for key in keys(projects) : { key = key, team = team }]
  ])
  owners     = { for placement in local.placements : placement.key => placement.team... }
  duplicates = [for key, teams in local.owners : "${key} (${join(", ", teams)})" if length(teams) > 1]

  unknown_gates = [for key, project in local.projects : "${key}: ${project.gate}" if project.gate != null && !contains(keys(module.platform_data.quality_gates), coalesce(project.gate, "-"))]
  unknown_profiles = flatten([
    for key, project in local.projects : [
      for language, name in project.profiles : "${key}: ${language}/${name}" if !contains(keys(lookup(module.platform_data.quality_profiles, language, {})), name)
    ]
  ])

  team_portfolios = {
    for team in keys(local.teams) : "team-${team}" => {
      name           = "Team ${team}"
      description    = "The projects with the tag team-${team}."
      selection_mode = "TAGS"
      tags           = ["team-${team}"]
    }
  }
}
