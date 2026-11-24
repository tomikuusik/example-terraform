# ① INPUTS: the platform data (platform/*.tf) and this environment's options and secrets.
module "platform_data" {
  source = "../../platform"
}

# Another environment (environments/<env>) is a copy of this directory with its own backend,
# and here what it changes - see README "Add another environment":
#   overlay             = { instance = { settings = { "sonar.core.serverBaseURL" = "https://sonar-test.example.com" } } }
#   extra_projects_dirs = ["${path.root}/projects"]
#   exclude_projects    = ["acme:legacy"]
#   project_overrides   = { "acme:billing" = { quality_gate = "relaxed" } }
# Resources only that environment has go in plain .tf files next to this one; module.stack
# outputs projects, quality_gate_names, quality_profile_names and alm_keys for them.
module "stack" {
  source = "../../modules/stack"

  data_dir                 = "${path.root}/../.."
  platform                 = module.platform_data
  permission_template_name = var.permission_template_name
  secured_settings         = var.secured_settings
  alm_secrets              = var.alm_secrets
}
