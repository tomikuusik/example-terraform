# An example environment: the same platform data and data files as environments/main, plus what this
# instance changes. Each feature an environment can use is shown once; see README.md here.

# ① The platform data (modules/defaults) after this environment's overlay. Maps merge key by key, a null
# value removes the key, lists and scalars replace.
module "defaults" {
  source = "../../modules/defaults"

  overlay = {
    conventions = {
      permission_sets = { auditor = ["codeviewer", "user"] } # a permission set only this instance has
      standard_groups = { example-auditors = "auditor" }     # one more group on every project and in the template
      standard_tags   = ["example"]                          # replaces the standard tags
    }
    # This instance's own values; the shared defaults have none of them.
    instance = {
      settings = { "sonar.core.serverBaseURL" = "https://sonar-example.acme.example" }
      # secured_settings = ["sonar.auth.github.clientSecret.secured"] # values: TF_VAR_secured_settings
    }
    # alm = { github = { url = "https://api.github.com/", app_id = "123", client_id = "Iv1.abc" } } # a shared key's details
  }
}

# ② The instance-wide resources. The template grants the standard groups, so they wait for the group
# this environment creates itself (custom.tf).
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

# ③ The data files (../../data) plus projects only this environment has: a folder tree in files
# (projects/ here) and a folder in HCL, both joining the data's tree; then a last precedence layer.
module "data" {
  source   = "../../modules/data"
  data_dir = "${path.root}/../../data"

  extra_projects_dirs = ["${path.root}/projects"]
  folders = [{
    path     = "showcase/hcl"
    defaults = { settings = { "sonar.cpd.exclusions" = "**/generated/**" } } # wins over showcase/_defaults.yml
    projects = { "example:hcl" = { name = "Example HCL project", tags = ["hcl"] } }
  }]
  project_overrides = { "example:demo" = { visibility = "public" } }
  # exclude_projects = ["acme:legacy"] # a key from data/projects this instance does not manage
}

# ④ The conventions after the overlay, applied to every project (here: example-auditors and the tag
# example); gates, profiles, projects, views, after the instance-wide resources and this environment's group.
module "stack" {
  source     = "../../modules/stack"
  depends_on = [module.platform, sonarqube_group.example]

  conventions = module.defaults.conventions
  alm         = module.defaults.alm

  quality  = module.data.quality
  projects = module.data.projects
  views    = module.data.views
}
