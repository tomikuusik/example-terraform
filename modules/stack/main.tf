resource "sonarqube_qualitygate" "this" {
  for_each   = var.gates
  name       = each.value.name
  is_default = each.value.is_default

  dynamic "condition" {
    for_each = each.value.conditions
    content {
      metric    = condition.value.metric
      op        = condition.value.op
      threshold = condition.value.threshold
    }
  }
}

resource "sonarqube_qualityprofile" "this" {
  for_each   = var.profiles
  name       = each.value.name
  language   = each.value.language
  parent     = each.value.parent
  is_default = each.value.is_default

  lifecycle {
    prevent_destroy = true
    # parent: not read back by the importer; is_default: moved in the UI
    ignore_changes = [parent, is_default]
  }
}

resource "sonarqube_qualityprofile_usergroup_association" "this" {
  for_each     = var.profile_editors
  profile_name = sonarqube_qualityprofile.this[each.value.profile].name
  language     = sonarqube_qualityprofile.this[each.value.profile].language
  group_name   = each.value.group
  login_name   = each.value.user
}

resource "sonarqube_qualityprofile_activate_rule" "this" {
  for_each = var.rule_activations
  key      = sonarqube_qualityprofile.this[each.value.profile].key
  rule     = each.value.rule
  severity = each.value.severity
  params   = length(each.value.params) == 0 ? null : join(";", [for k, v in each.value.params : "${k}=${v}"])
}

resource "sonarqube_qualityprofile_deactivate_rule" "this" {
  for_each = var.rule_deactivations
  key      = sonarqube_qualityprofile.this[each.value.profile].key
  rule     = each.value.rule
}

locals {
  projects = {
    for key, p in var.projects : key => merge(p, {
      group_roles = { for group, set in merge(var.standard_groups, p.group_roles) : group => set if !contains(p.exclude_standard_groups, group) }
      tags        = sort(distinct([for tag in concat(var.standard_tags, p.tags) : replace(lower(tag), "/[^a-z0-9._+#-]/", "-")]))
    })
  }

  # never listed on the project, so granting them would show as a change in every plan
  unlisted_permissions = { for key, p in var.projects : key => concat(p.visibility == "public" ? ["codeviewer", "user"] : [], ["architectureadmin"]) }

  group_permissions = {
    for key, p in local.projects : key => { for group, set in p.group_roles : group => sort(setsubtract(var.permission_sets[set], local.unlisted_permissions[key])) }
  }
  user_permissions = {
    for key, p in local.projects : key => { for user, set in p.user_roles : user => sort(setsubtract(var.permission_sets[set], local.unlisted_permissions[key])) }
  }

  resolved = {
    for key, p in local.projects : key => merge(p, {
      group_permissions = { for group, perms in local.group_permissions[key] : group => perms if length(perms) > 0 }
      user_permissions  = { for user, perms in local.user_permissions[key] : user => perms if length(perms) > 0 }
    })
  }
}

module "project" {
  source   = "../project"
  for_each = local.resolved
  # the associations name their gate and profile as strings
  depends_on = [sonarqube_qualitygate.this, sonarqube_qualityprofile.this]

  key               = each.value.key
  name              = each.value.name
  visibility        = each.value.visibility
  quality_gate      = each.value.quality_gate
  quality_profiles  = each.value.quality_profiles
  tags              = each.value.tags
  group_permissions = each.value.group_permissions
  user_permissions  = each.value.user_permissions
  settings          = each.value.settings
  multi_settings    = each.value.multi_settings
  field_settings    = each.value.field_settings
  links             = each.value.links
  main_branch       = each.value.main_branch
  new_code_period   = each.value.new_code_period
  binding           = each.value.binding
}

resource "sonarqube_application" "this" {
  for_each    = var.applications
  key         = each.key
  name        = each.value.name
  description = each.value.description
  visibility  = each.value.visibility
  tags        = each.value.tags
  projects    = [for p in each.value.projects : module.project[p].key]
}

resource "sonarqube_portfolio" "this" {
  for_each       = var.portfolios
  key            = each.key
  name           = each.value.name
  description    = each.value.description
  visibility     = each.value.visibility
  selection_mode = each.value.selection_mode
  regexp         = each.value.regexp
  tags           = each.value.tags
  applications   = [for a in each.value.applications : sonarqube_application.this[a].key]

  dynamic "selected_projects" {
    for_each = each.value.projects
    content {
      project_key = module.project[selected_projects.value].key
    }
  }
}
