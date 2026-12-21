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

  key        = each.key
  name       = each.value.name
  visibility = each.value.visibility
  tags       = each.value.tags
  gate       = each.value.gate
  profiles   = each.value.profiles
  alm        = each.value.alm
  repo       = each.value.repo
  monorepo   = each.value.monorepo

  summary_comment_enabled = each.value.summary_comment_enabled
}

module "application" {
  source   = "../../../modules/application"
  for_each = local.applications

  key         = each.key
  name        = each.value.name
  description = each.value.description
  visibility  = each.value.visibility
  tags        = each.value.tags
  projects    = each.value.projects

  depends_on = [module.project]
}
