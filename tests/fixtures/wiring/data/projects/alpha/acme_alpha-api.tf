module "acme_alpha_api" {
  source           = "../../../modules/project"
  key              = "acme:alpha-api"
  name             = "Alpha API"
  conventions      = var.conventions
  quality_gate     = var.gates.strict.name
  quality_profiles = { java = var.profiles.java_base.name }
  group_roles      = { "Team Alpha" = "reader" }
}
