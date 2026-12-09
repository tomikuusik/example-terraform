resource "sonarqube_qualityprofile" "this" {
  name       = var.name
  language   = var.language
  parent     = var.parent
  is_default = var.is_default

  lifecycle {
    prevent_destroy = var.prevent_destroy
    ignore_changes  = [parent, is_default]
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

check "creation_only_inputs" {
  assert {
    condition     = sonarqube_qualityprofile.this.parent == null || sonarqube_qualityprofile.this.parent == var.parent
    error_message = "${var.language}/${var.name}: parent is ${jsonencode(var.parent)} in the file but ${jsonencode(sonarqube_qualityprofile.this.parent)} at creation; the apply ignores it. Change the parent in the UI (Quality Profiles > Change parent), or set the file back."
  }
  assert {
    condition     = sonarqube_qualityprofile.this.is_default == var.is_default
    error_message = "${var.language}/${var.name}: is_default is ${var.is_default} in the file but ${sonarqube_qualityprofile.this.is_default} in SonarQube; the apply ignores it. Set the default in the UI (Quality Profiles > Set as Default), then make the files match."
  }
}
