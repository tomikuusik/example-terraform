# ① modules/defaults: the platform data every instance shares (the defaults in its variables.tf), after
# this instance's overlay: its URL, auth, secured setting keys and GitHub integration details, in
# terraform.auto.tfvars.json (written by the bootstrap). Another environment (environments/<env>) is a
# copy of this directory with its own backend and overlay - see README "Add another environment".
module "defaults" {
  source  = "../../modules/defaults"
  overlay = var.overlay
}

# ② modules/platform: checks the platform data and creates the instance-wide resources.
module "platform" {
  source = "../../modules/platform"

  conventions = module.defaults.conventions
  instance    = module.defaults.instance
  alm         = module.defaults.alm

  permission_template_name = var.permission_template_name
  secured_settings         = var.secured_settings
  alm_secrets              = var.alm_secrets
}

# ③ modules/data: the data files (data/) and this environment's project options, merged:
#   extra_projects_dirs = ["${path.root}/projects"]
#   exclude_projects    = ["acme:legacy"]
#   project_overrides   = { "acme:billing" = { quality_gate = "relaxed" } }
module "data" {
  source   = "../../modules/data"
  data_dir = "${path.root}/../../data"
}

# ④ modules/stack: the conventions applied to the projects (standard groups and tags, permission sets);
# gates, profiles, projects, views, after the instance-wide resources (new projects get the template's
# grants, bindings need their integration). Resources only one environment has go in plain .tf files
# next to this one; module.defaults outputs conventions, instance and alm, module.platform alm_keys, and
# module.stack projects, projects_resolved, quality_gate_names and quality_profile_names.
module "stack" {
  source     = "../../modules/stack"
  depends_on = [module.platform]

  conventions = module.defaults.conventions
  alm         = module.defaults.alm

  quality  = module.data.quality
  projects = module.data.projects
  views    = module.data.views
}
