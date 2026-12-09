locals {
  grants = {
    for pair in setproduct(keys(var.projects), keys(var.rules.group_permissions)) : "${pair[0]}/${pair[1]}" => {
      project     = pair[0]
      group       = pair[1]
      permissions = sort(setsubtract(var.rules.group_permissions[pair[1]], concat(var.projects[pair[0]].visibility == "public" ? ["codeviewer", "user"] : [], ["architectureadmin"])))
    }
  }
}

resource "sonarqube_project" "this" {
  for_each             = var.projects
  project              = each.key
  name                 = each.value.name
  visibility           = each.value.visibility
  retrieve_badge_token = false

  lifecycle {
    prevent_destroy = var.prevent_destroy
    ignore_changes  = all
  }
}

resource "sonarqube_project_links" "guide" {
  for_each    = var.rules.link == null ? {} : var.projects
  project_key = sonarqube_project.this[each.key].project
  name        = var.rules.link.name
  url         = var.rules.link.url
}

resource "sonarqube_permissions" "groups" {
  for_each    = { for k, v in local.grants : k => v if length(v.permissions) > 0 }
  project_key = sonarqube_project.this[each.value.project].project
  group_name  = each.value.group
  permissions = each.value.permissions
}

resource "sonarqube_qualitygate_project_association" "this" {
  for_each   = var.rules.quality_gate == null ? {} : var.projects
  gatename   = var.rules.quality_gate
  projectkey = sonarqube_project.this[each.key].project
}
