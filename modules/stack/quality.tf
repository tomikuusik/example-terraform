# ④ INSTANCE: quality gates and profiles, from config/quality_gates and config/quality_profiles.
resource "sonarqube_qualitygate" "this" {
  for_each   = var.data.quality_gates
  name       = each.value.name
  is_default = try(each.value.is_default, false)

  dynamic "condition" {
    for_each = try(each.value.conditions, [])
    content {
      metric    = condition.value.metric
      op        = condition.value.op
      threshold = condition.value.threshold
    }
  }
}

# Created here; its rules are tuned in the UI (inherited from parent, changed by its editors).
resource "sonarqube_qualityprofile" "this" {
  for_each   = var.data.profiles
  name       = each.value.name
  language   = each.value.language
  parent     = try(each.value.parent, null)
  is_default = try(each.value.is_default, false)

  lifecycle {
    # A replace deletes the profile, its UI-tuned rules and every profile inheriting from it.
    # name / language changes stop the plan; parent (not read back by the importer) and
    # is_default (moved in the UI) are set at creation only.
    prevent_destroy = true
    ignore_changes  = [parent, is_default]
  }
}

resource "sonarqube_qualityprofile_usergroup_association" "this" {
  for_each     = var.data.profile_editors
  profile_name = sonarqube_qualityprofile.this[each.value.profile].name
  language     = sonarqube_qualityprofile.this[each.value.profile].language
  group_name   = each.value.group
  login_name   = each.value.user
}
