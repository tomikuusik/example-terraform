# What this environment sets itself. The other .tf files but backend.tf, teams.tf and variables.tf are the same in every environment.
locals {
  managed = null # every team; or the teams that this environment has so far, such as ["payments"]

  quality_gates        = module.platform_data.quality_gates
  quality_profiles     = module.platform_data.quality_profiles
  permission_templates = module.platform_data.permission_templates

  settings = merge(module.platform_data.settings, {
    "sonar.core.serverBaseURL" = { value = var.sonar_host }
  })

  github_integrations = {}

  projects     = module.projects_data.projects
  applications = module.projects_data.applications

  # Portfolios need Enterprise edition: on an instance below it, write portfolios = {}.
  portfolios = merge(module.projects_data.team_portfolios, module.projects_data.portfolios)
}
