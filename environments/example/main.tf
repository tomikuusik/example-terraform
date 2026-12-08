module "platform" {
  source = "../../modules/platform"

  permission_sets      = local.permission_sets
  standard_groups      = local.standard_groups
  settings             = local.settings
  multi_settings       = local.multi_settings
  field_settings       = local.field_settings
  secured_setting_keys = local.secured_setting_keys
  new_code_period      = local.new_code_period
  alm                  = local.alm
  standard_tags        = local.standard_tags
  project_key_pattern  = local.project_key_pattern
  after                = [sonarqube_group.example]

  permission_template_name = local.permission_template_name
  secured_settings         = var.secured_settings
  alm_secrets              = var.alm_secrets
}

# The shared gates and profiles; none of data/projects' teams: this instance has its own folder.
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
