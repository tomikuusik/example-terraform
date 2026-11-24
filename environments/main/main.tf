# ① + ② + ③ modules/data: the platform data (platform/), the data files and this environment's options,
# resolved. Another environment (environments/<env>) is a copy of this directory with its own backend,
# and here what it changes - see README "Add another environment":
#   overlay             = { instance = { settings = { "sonar.core.serverBaseURL" = "https://sonar-test.example.com" } } }
#   extra_projects_dirs = ["${path.root}/projects"]
#   exclude_projects    = ["acme:legacy"]
#   project_overrides   = { "acme:billing" = { quality_gate = "relaxed" } }
module "data" {
  source   = "../../modules/data"
  data_dir = "${path.root}/../.."
}

# ④ - ⑥ modules/stack: the resources. Resources only one environment has go in plain .tf files next
# to this one; module.stack outputs projects, quality_gate_names, quality_profile_names and alm_keys for them.
module "stack" {
  source = "../../modules/stack"

  conventions = module.data.conventions
  instance    = module.data.instance
  alm         = module.data.alm
  quality     = module.data.quality
  projects    = module.data.projects
  views       = module.data.views

  permission_template_name = var.permission_template_name
  secured_settings         = var.secured_settings
  alm_secrets              = var.alm_secrets
}
