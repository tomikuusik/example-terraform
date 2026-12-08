# Written by the bootstrap (generate/config); the teams: teams.tf (mise run folders).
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

  permission_template_name = local.permission_template_name
  secured_settings         = var.secured_settings
  alm_secrets              = var.alm_secrets
}

module "gates" {
  source = "../../data/quality_gates"
}

module "profiles" {
  source = "../../data/quality_profiles"
}

module "applications" {
  source   = "../../data/applications"
  projects = local.projects
}

module "portfolios" {
  source       = "../../data/portfolios"
  projects     = local.projects
  applications = module.applications.all
}
