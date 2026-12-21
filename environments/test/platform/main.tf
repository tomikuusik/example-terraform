module "platform_data" {
  source = "../../../data/platform"
}

module "projects_data" {
  source = "../../../data/projects"
}

locals {
  quality_gates        = module.platform_data.quality_gates
  quality_profiles     = module.platform_data.quality_profiles
  permission_templates = module.platform_data.permission_templates
  portfolios           = merge(module.projects_data.team_portfolios, module.projects_data.portfolios)

  settings = merge(module.platform_data.settings, {
    "sonar.core.serverBaseURL" = { value = var.sonar_host }
  })

  github_integrations = {}
}

module "platform" {
  source = "../../../modules/platform"

  quality_gates        = local.quality_gates
  quality_profiles     = local.quality_profiles
  permission_templates = local.permission_templates
  portfolios           = local.portfolios

  settings               = local.settings
  secured_settings       = module.platform_data.secured_settings
  secured_setting_values = var.secured_setting_values
  new_code_period        = module.platform_data.new_code_period

  github_integrations = local.github_integrations
  github_secrets      = var.github_secrets
}
