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
  after                = [sonarqube_group.example]

  permission_template_name = var.permission_template_name
  secured_settings         = var.secured_settings
  alm_secrets              = var.alm_secrets
}

module "data" {
  source   = "../../modules/data"
  data_dir = "${path.root}/../../data"

  extra_projects_dirs = ["${path.root}/projects"]
  project_overrides   = { "example:demo" = { visibility = "public", tags = ["showcase"] } }
}

module "stack" {
  source     = "../../modules/stack"
  depends_on = [module.platform, sonarqube_group.example]

  permission_sets     = var.permission_sets
  standard_groups     = var.standard_groups
  standard_tags       = var.standard_tags
  project_key_pattern = var.project_key_pattern
  alm_keys            = keys(var.alm)

  gates           = module.data.gates
  profiles        = module.data.profiles
  profile_editors = module.data.profile_editors
  projects        = module.data.projects
  applications    = module.data.applications
  portfolios      = module.data.portfolios
}
