# ① modules/platform: the platform data (the defaults in its variables.tf), after this
# environment's changes, and the instance-wide resources. Another environment (environments/<env>) is a
# copy of this directory with its own backend, and here what it changes - see README "Add another environment":
#   overlay = { instance = { settings = { "sonar.core.serverBaseURL" = "https://sonar-test.example.com" } } }
module "platform" {
  source = "../../modules/platform"

  permission_template_name = var.permission_template_name
  secured_settings         = var.secured_settings
  alm_secrets              = var.alm_secrets
}

# ② modules/data: the data files (config/, projects/) and this environment's project options, resolved:
#   extra_projects_dirs = ["${path.root}/projects"]
#   exclude_projects    = ["acme:legacy"]
#   project_overrides   = { "acme:billing" = { quality_gate = "relaxed" } }
module "data" {
  source      = "../../modules/data"
  data_dir    = "${path.root}/../.."
  conventions = module.platform.conventions
  alm         = module.platform.alm
}

# ③ modules/stack: gates, profiles, projects, views. Resources only one environment has go in plain .tf
# files next to this one; module.platform outputs conventions, instance, alm and alm_keys, and
# module.stack projects, quality_gate_names and quality_profile_names for them.
module "stack" {
  source = "../../modules/stack"

  permission_template = module.platform.permission_template
  alm_keys            = module.platform.alm_keys
  quality             = module.data.quality
  projects            = module.data.projects
  views               = module.data.views
}
