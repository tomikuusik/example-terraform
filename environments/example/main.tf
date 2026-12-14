module "platform" {
  source = "../../modules/platform"

  permission_sets      = var.permission_sets
  standard_groups      = var.standard_groups
  settings             = var.settings
  multi_settings       = var.multi_settings
  field_settings       = var.field_settings
  secured_setting_keys = var.secured_setting_keys
  new_code_period      = var.new_code_period
  alm                  = var.alm
  standard_tags        = var.standard_tags
  project_key_pattern  = var.project_key_pattern
  after                = [sonarqube_group.example]

  permission_template_name = var.permission_template_name
  secured_settings         = var.secured_settings
  alm_secrets              = var.alm_secrets
}

module "gates" {
  source = "../../data/quality_gates"
}

module "profiles" {
  source = "../../data/quality_profiles"
}

module "team_demo" {
  source      = "./projects/demo"
  depends_on  = [module.platform, sonarqube_group.example]
  gates       = module.gates.all
  profiles    = module.profiles.all
  conventions = module.platform.conventions
}

module "applications" {
  source   = "../../data/applications"
  projects = module.team_demo.projects
}

module "portfolios" {
  source       = "../../data/portfolios"
  projects     = module.team_demo.projects
  applications = module.applications.all
}
