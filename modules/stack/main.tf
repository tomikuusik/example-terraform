module "gate" {
  source   = "../gate"
  for_each = var.gates

  name       = each.value.name
  is_default = each.value.is_default
  conditions = each.value.conditions
}

module "profile" {
  source   = "../profile"
  for_each = var.profiles

  name       = each.value.name
  language   = each.value.language
  parent     = each.value.parent
  is_default = each.value.is_default
  editors    = each.value.editors
  activate   = each.value.rules.activate
  deactivate = each.value.rules.deactivate
}

locals {
  conventions = {
    permission_sets = var.permission_sets
    standard_groups = var.standard_groups
    standard_tags   = var.standard_tags
    key_pattern     = var.project_key_pattern
    alm_keys        = var.alm_keys
  }
}

module "project" {
  source   = "../project"
  for_each = var.projects
  # the associations name their gate and profile as strings
  depends_on = [module.gate, module.profile]

  conventions             = local.conventions
  key                     = each.value.key
  name                    = each.value.name
  visibility              = each.value.visibility
  quality_gate            = each.value.quality_gate
  quality_profiles        = each.value.quality_profiles
  tags                    = each.value.tags
  group_roles             = each.value.group_roles
  user_roles              = each.value.user_roles
  exclude_standard_groups = each.value.exclude_standard_groups
  settings                = each.value.settings
  multi_settings          = each.value.multi_settings
  field_settings          = each.value.field_settings
  links                   = each.value.links
  main_branch             = each.value.main_branch
  new_code_period         = each.value.new_code_period
  binding                 = each.value.binding
}

module "application" {
  source   = "../application"
  for_each = var.applications

  key         = each.key
  name        = each.value.name
  description = each.value.description
  visibility  = each.value.visibility
  tags        = each.value.tags
  projects    = [for p in each.value.projects : module.project[p].key]
}

module "portfolio" {
  source   = "../portfolio"
  for_each = var.portfolios

  key            = each.key
  name           = each.value.name
  description    = each.value.description
  visibility     = each.value.visibility
  selection_mode = each.value.selection_mode
  regexp         = each.value.regexp
  tags           = each.value.tags
  projects       = [for p in each.value.projects : module.project[p].key]
  applications   = [for a in each.value.applications : module.application[a].key]
}
