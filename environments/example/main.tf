module "defaults" {
  source = "../../modules/defaults"

  overlay = {
    conventions = {
      permission_sets = { auditor = ["codeviewer", "user"] }
      standard_groups = { example-auditors = "auditor" }
      standard_tags   = ["example"]
    }
    instance = {
      settings = { "sonar.core.serverBaseURL" = "https://sonar-example.acme.example" }
    }
  }
}

module "platform" {
  source = "../../modules/platform"

  conventions = module.defaults.conventions
  instance    = module.defaults.instance
  alm         = module.defaults.alm
  after       = [sonarqube_group.example]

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

  conventions = module.defaults.conventions
  alm         = module.defaults.alm

  quality  = module.data.quality
  projects = module.data.projects
  views    = module.data.views
}
