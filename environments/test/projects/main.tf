module "projects_data" {
  source = "../../../data/projects"
}

locals {
  projects     = module.projects_data.projects
  applications = module.projects_data.applications

  # Portfolios need Enterprise edition: on an instance below it, write portfolios = {}.
  portfolios = merge(module.projects_data.team_portfolios, module.projects_data.portfolios)
}

module "project" {
  source   = "../../../modules/project"
  for_each = local.projects

  key     = each.key
  project = each.value
}

module "application" {
  source   = "../../../modules/application"
  for_each = local.applications

  key         = each.key
  application = each.value

  depends_on = [module.project]
}

module "portfolio" {
  source   = "../../../modules/portfolio"
  for_each = local.portfolios

  key       = each.key
  portfolio = each.value

  depends_on = [module.project, module.application]
}
