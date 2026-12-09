module "team_alpha" {
  source      = "../../data/projects/alpha"
  depends_on  = [module.platform]
  gates       = module.gates.all
  profiles    = module.profiles.all
  conventions = module.platform.conventions
}

module "team_beta" {
  source      = "../../data/projects/beta"
  depends_on  = [module.platform]
  gates       = module.gates.all
  profiles    = module.profiles.all
  conventions = module.platform.conventions
}

module "own_applications" {
  source   = "./applications"
  projects = local.view_projects
}

locals {
  projects = merge(module.team_alpha.projects, module.team_beta.projects)
  resolved = merge(module.team_alpha.resolved, module.team_beta.resolved)
}
