module "platform_data" {
  source = "../../platform"
}

# Another environment (environments/<env>) is a copy of this directory with its own backend,
# and here what it changes - see README "Add another environment":
#   overlay             = { instance = { settings = { "sonar.core.serverBaseURL" = "https://sonar-test.example.com" } } }
#   extra_projects_dirs = ["${path.root}/projects"]
#   exclude_projects    = ["acme:legacy"]
#   project_overrides   = { "acme:billing" = { quality_gate = "relaxed" } }
module "stack" {
  source = "../../modules/stack"

  data_dir                 = "${path.root}/../.."
  platform                 = module.platform_data
  edition                  = var.edition
  permission_template_name = var.permission_template_name
  secured_settings         = var.secured_settings
  alm_secrets              = var.alm_secrets
}
