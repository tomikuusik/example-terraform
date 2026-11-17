locals {
  profiles = merge([
    for lang, by_slug in var.quality_profiles : { for slug, p in by_slug : "${lang}/${slug}" => p }
  ]...)
}

# ---------------------------------------------------------------- DEMO ONLY
# A fresh local SonarQube has none of these. In the real setup groups come from AD/SCIM
# and users from SSO, so these two resources do not exist there.
resource "sonarqube_group" "demo" {
  for_each    = toset(concat(keys(var.conventions.standard_groups), var.demo_groups))
  name        = each.key
  description = "Demo only - created by modules/platform."
}

resource "sonarqube_user" "demo" {
  for_each   = toset(var.demo_users)
  login_name = each.key
  name       = each.key
  is_local   = false
}

# Global admin alone does not grant project permissions on private projects; the account
# OpenTofu runs as gets them through the standard service group (via the template).
resource "sonarqube_group_member" "demo_service_account" {
  count      = var.demo_service_account == null ? 0 : 1
  name       = sonarqube_group.demo[var.demo_service_account.group].name
  login_name = var.demo_service_account.login
}

# ---------------------------------------------------------------- permission template
# Default template = permissions every NEW project gets at creation. The same
# standard_groups are also applied to every managed project (factory data_merges).
resource "sonarqube_permission_template" "default" {
  name        = var.permission_template_name
  description = "Managed by OpenTofu from config/conventions.yaml"
  default     = true

  lifecycle {
    prevent_destroy = true
  }
}

resource "sonarqube_permissions" "template" {
  for_each = var.conventions.standard_groups
  # By name, not ID: the name is known at plan time and survives re-creating the template.
  template_name = sonarqube_permission_template.default.name
  group_name    = sonarqube_group.demo[each.key].name
  permissions   = var.conventions.permission_sets[each.value]
}

# ---------------------------------------------------------------- quality gates
resource "sonarqube_qualitygate" "this" {
  for_each   = var.quality_gates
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

# ---------------------------------------------------------------- quality profiles
# Only the profile and its parent are managed - rule activations are deliberately not.
resource "sonarqube_qualityprofile" "this" {
  for_each   = local.profiles
  name       = each.value.name
  language   = each.value.language
  parent     = each.value.parent
  is_default = each.value.is_default
}

# ---------------------------------------------------------------- instance settings
resource "sonarqube_setting" "this" {
  for_each = var.instance_settings
  key      = each.key
  value    = each.value
}
