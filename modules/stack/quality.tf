resource "sonarqube_qualitygate" "this" {
  for_each   = var.quality.gates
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
  for_each   = var.quality.profiles
  name       = each.value.name
  language   = each.value.language
  parent     = each.value.parent
  is_default = each.value.is_default

  lifecycle {
    # a replace deletes the profile, its UI-tuned rules and every child profile
    prevent_destroy = true
    # parent: not read back by the importer; is_default: moved in the UI
    ignore_changes = [parent, is_default]
  }
}

resource "sonarqube_qualityprofile_usergroup_association" "this" {
  for_each     = var.quality.profile_editors
  profile_name = sonarqube_qualityprofile.this[each.value.profile].name
  language     = sonarqube_qualityprofile.this[each.value.profile].language
  group_name   = each.value.group
  login_name   = each.value.user
}
