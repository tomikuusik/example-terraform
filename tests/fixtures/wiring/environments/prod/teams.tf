module "team_alpha" {
  source      = "../../data/projects/alpha"
  gates       = module.gates.all
  profiles    = module.profiles.all
  conventions = module.platform.conventions
  depends_on  = [module.platform]
}

module "team_beta" {
  source      = "../../data/projects/beta"
  gates       = module.gates.all
  profiles    = module.profiles.all
  conventions = module.platform.conventions
  depends_on  = [module.platform]
}

module "own_applications" {
  source   = "./applications"
  projects = local.view_projects
}

locals {
  projects = merge(module.team_alpha.projects, module.team_beta.projects)
  resolved = merge(module.team_alpha.resolved, module.team_beta.resolved)
}
