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
  after                = [sonarqube_group.example]

  permission_template_name = local.permission_template_name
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

  permission_sets     = local.permission_sets
  standard_groups     = local.standard_groups
  standard_tags       = local.standard_tags
  project_key_pattern = local.project_key_pattern
  alm_keys            = keys(local.alm)

  gates              = module.data.gates
  profiles           = module.data.profiles
  profile_editors    = module.data.profile_editors
  rule_activations   = module.data.rule_activations
  rule_deactivations = module.data.rule_deactivations
  projects           = module.data.projects
  applications       = module.data.applications
  portfolios         = module.data.portfolios
}
