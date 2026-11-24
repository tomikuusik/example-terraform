module "defaults" {
  source  = "../../modules/defaults"
  overlay = var.overlay
}

module "platform" {
  source = "../../modules/platform"

  conventions = module.defaults.conventions
  instance    = module.defaults.instance
  alm         = module.defaults.alm

  permission_template_name = var.permission_template_name
  secured_settings         = var.secured_settings
  alm_secrets              = var.alm_secrets
}

module "data" {
  source   = "../../modules/data"
  data_dir = "${path.root}/../../data"
}

module "stack" {
  source     = "../../modules/stack"
  depends_on = [module.platform]

  conventions = module.defaults.conventions
  alm         = module.defaults.alm

  quality  = module.data.quality
  projects = module.data.projects
  views    = module.data.views
}
