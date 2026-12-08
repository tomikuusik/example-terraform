resource "sonarqube_qualityprofile" "this" {
  name       = var.name
  language   = var.language
  parent     = var.parent
  is_default = var.is_default

  lifecycle {
    prevent_destroy = true
    # parent: not read back by the importer; is_default: moved in the UI
    ignore_changes = [parent, is_default]
  }
}

resource "sonarqube_qualityprofile_usergroup_association" "this" {
  for_each = merge(
    { for group in var.editors.groups : "group:${group}" => { group = group, user = null } },
    { for user in var.editors.users : "user:${user}" => { group = null, user = user } },
  )
  profile_name = sonarqube_qualityprofile.this.name
  language     = sonarqube_qualityprofile.this.language
  group_name   = each.value.group
  login_name   = each.value.user
}

resource "sonarqube_qualityprofile_activate_rule" "this" {
  for_each = var.activate
  key      = sonarqube_qualityprofile.this.key
  rule     = each.key
  severity = each.value.severity
  params   = length(each.value.params) == 0 ? null : join(";", [for k, v in each.value.params : "${k}=${v}"])
}

resource "sonarqube_qualityprofile_deactivate_rule" "this" {
  for_each = toset(var.deactivate)
  key      = sonarqube_qualityprofile.this.key
  rule     = each.key
}
