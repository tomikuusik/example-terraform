module "projects_data" {
  source = "../../../data/projects"
}

locals {
  projects     = module.projects_data.projects
  applications = module.projects_data.applications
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
