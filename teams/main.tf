module "platform_data" {
  source = "../platform"
}

# Here, not in the team folders, so that no team folder can skip it.
module "schema" {
  source   = "./_schema"
  for_each = local.with_defaults

  projects = each.value
  raw      = each.value
}

locals {
  folders = toset([for file in fileset(path.module, "*/data/outputs.tf") : split("/", file)[0] if !startswith(file, "_")])

  # Here too, so that no team folder needs code for it.
  defaults      = { for team in keys(local.teams) : team => merge([for file in fileset(path.module, "${team}/data/defaults.json") : jsondecode(file("${path.module}/${file}"))]...) }
  with_defaults = { for team, projects in local.teams : team => { for key, project in projects : key => merge(local.defaults[team], project) } }

  projects = merge([
    for team, checked in module.schema : {
      for key, project in checked.projects : key => merge(project, {
        team = team
        tags = sort(distinct(concat(project.tags, ["team-${team}"])))
        gate = lookup(local.exceptions, key, project.gate)
      })
    }
  ]...)

  # After its last day an exception names the project's own gate or the default one: without a name, the weaker gate would stay.
  own_gates    = merge([for team in values(module.schema) : { for key, project in team.projects : key => project.gate }]...)
  default_gate = one([for name, gate in module.platform_data.quality_gates : name if try(gate.is_default, false)])
  exceptions = { for exception in module.platform_data.gate_exceptions : exception.project =>
    timecmp(plantimestamp(), timeadd("${exception.until}T00:00:00Z", "24h")) < 0 ? exception.gate : try(coalesce(local.own_gates[exception.project], local.default_gate), null)
  }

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

  managed = var.managed == null ? toset(keys(local.teams)) : var.managed

  # Held back: the projects of the other teams, and the applications and portfolios that list something held back.
  other_projects     = [for key, project in local.projects : key if !contains(local.managed, project.team)]
  other_applications = [for key, application in local.applications : key if length(setintersection(lookup(application, "projects", []), local.other_projects)) > 0]
  other_portfolios = [
    for key, portfolio in local.portfolios : key
    if length(setintersection(concat(lookup(portfolio, "projects", []), lookup(portfolio, "applications", [])), concat(local.other_projects, local.other_applications))) > 0
  ]

  # As in platform/attributes.tf.
  unknown_attributes = merge(
    { for key, application in local.applications : "application ${key}" => setsubtract(keys(application), ["description", "name", "projects", "tags", "visibility"]) },
    { for key, portfolio in local.portfolios : "portfolio ${key}" => setsubtract(keys(portfolio), ["applications", "description", "name", "projects", "regexp", "selection_mode", "tags", "visibility"]) },
  )

  team_portfolios = {
    for team in local.managed : "team-${team}" => {
      name           = "Team ${team}"
      description    = "The projects with the tag team-${team}."
      selection_mode = "TAGS"
      tags           = ["team-${team}"]
    }
  }
}
