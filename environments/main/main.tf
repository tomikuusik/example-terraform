# ① modules/platform: the platform data (its defaults: conventions.tf, instance.tf, alm.tf), after this
# environment's changes. Another environment (environments/<env>) is a copy of this directory with its
# own backend, and here what it changes - see README "Add another environment":
#   overlay = { instance = { settings = { "sonar.core.serverBaseURL" = "https://sonar-test.example.com" } } }
module "platform" {
  source = "../../modules/platform"
}

# ② modules/data: the data files (config/, projects/) and this environment's project options, resolved:
#   extra_projects_dirs = ["${path.root}/projects"]
#   exclude_projects    = ["acme:legacy"]
#   project_overrides   = { "acme:billing" = { quality_gate = "relaxed" } }
module "data" {
  source   = "../../modules/data"
  data_dir = "${path.root}/../.."
}

# ③ modules/stack: the resources. Resources only one environment has go in plain .tf files next to this
# one; module.platform outputs conventions, instance and alm, and module.stack projects,
# quality_gate_names, quality_profile_names and alm_keys for them.
module "stack" {
  source = "../../modules/stack"

  conventions = module.platform.conventions
  instance    = module.platform.instance
  alm         = module.platform.alm
  quality     = module.data.quality
  projects    = module.data.projects
  views       = module.data.views

  permission_template_name = var.permission_template_name
  secured_settings         = var.secured_settings
  alm_secrets              = var.alm_secrets
}
