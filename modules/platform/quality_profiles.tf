locals {
  quality_profiles = merge([
    for language, profiles in var.quality_profiles : {
      for name, profile in profiles : "${language}/${name}" => merge(profile, { language = language, name = name })
    }
  ]...)

  profile_editors = merge([
    for key, profile in local.quality_profiles : merge(
      { for group in profile.editors.groups : "${key}/group:${group}" => { profile = key, group = group, user = null } },
      { for user in profile.editors.users : "${key}/user:${user}" => { profile = key, group = null, user = user } },
    )
  ]...)
}

resource "sonarqube_qualityprofile" "this" {
  for_each = local.quality_profiles

  name       = each.value.name
  language   = each.value.language
  parent     = each.value.parent
  is_default = each.value.is_default

  lifecycle {
    prevent_destroy = true
    ignore_changes  = [parent, is_default]
  }
}

resource "sonarqube_qualityprofile_usergroup_association" "this" {
  for_each = local.profile_editors

  profile_name = sonarqube_qualityprofile.this[each.value.profile].name
  language     = sonarqube_qualityprofile.this[each.value.profile].language
  group_name   = each.value.group
  login_name   = each.value.user
}

check "profile_creation_only_inputs" {
  assert {
    condition = alltrue([
      for key, profile in local.quality_profiles :
      sonarqube_qualityprofile.this[key].is_default == profile.is_default && contains([null, profile.parent], sonarqube_qualityprofile.this[key].parent)
    ])
    error_message = "parent and is_default of a quality profile are set at creation only; the apply ignores a later change. Change them in SonarQube (Quality Profiles), or set the data back: ${join(", ", [for key, profile in local.quality_profiles : key if sonarqube_qualityprofile.this[key].is_default != profile.is_default || !contains([null, profile.parent], sonarqube_qualityprofile.this[key].parent)])}."
  }
}
