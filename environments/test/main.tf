module "platform_data" {
  source = "../../data/platform"
}

module "projects_data" {
  source = "../../data/projects"
}

locals {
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

module "platform" {
  source = "../../modules/platform"

  quality_gates        = local.quality_gates
  permission_templates = local.permission_templates

  settings               = local.settings
  secured_settings       = module.platform_data.secured_settings
  secured_setting_values = var.secured_setting_values
  new_code_period        = module.platform_data.new_code_period

  github_integrations = local.github_integrations
  github_secrets      = var.github_secrets
}

module "quality_profiles" {
  source = "../../modules/quality_profiles"

  quality_profiles = local.quality_profiles
}

# A project names its gate, its profiles and its integration by name, so OpenTofu cannot see that they come first.
module "project" {
  source   = "../../modules/project"
  for_each = local.projects

  key     = each.key
  project = each.value

  depends_on = [module.platform, module.quality_profiles]
}

module "application" {
  source   = "../../modules/application"
  for_each = local.applications

  key         = each.key
  application = each.value

  depends_on = [module.project]
}

module "portfolio" {
  source   = "../../modules/portfolio"
  for_each = local.portfolios

  key       = each.key
  portfolio = each.value

  depends_on = [module.project, module.application]
}
