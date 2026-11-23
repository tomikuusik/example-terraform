# Instance-wide configuration. Groups and users are not created here: they exist already
# (local, AD, SCIM) and are referenced by name. Not managed on purpose: rules in profiles and
# custom rules (tuned in the UI by admins and profile editors), gate editors (gates are code),
# plugins (part of the server deployment; installing needs a restart).

# ---------------------------------------------------------------- permission template
# Default template = permissions every NEW project gets at creation. The same
# standard_groups are also applied to every managed project (factory data_merges).
resource "sonarqube_permission_template" "default" {
  name        = var.permission_template_name
  description = "Managed by OpenTofu from platform/conventions.tf"

  lifecycle {
    prevent_destroy = true
  }
}

resource "sonarqube_permission_template_default" "projects" {
  template_id = sonarqube_permission_template.default.id
  qualifier   = "TRK"
}

resource "sonarqube_permissions" "template" {
  for_each = var.conventions.standard_groups
  # By name, not ID: the name is known at plan time and survives re-creating the template.
  template_name = sonarqube_permission_template.default.name
  group_name    = each.key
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
# Created here; its rules are tuned in the UI (inherited from parent, changed by its editors).
resource "sonarqube_qualityprofile" "this" {
  for_each   = local.profiles
  name       = each.value.name
  language   = each.value.language
  parent     = each.value.parent
  is_default = each.value.is_default

  lifecycle {
    # A replace deletes the profile, its UI-tuned rules and every profile inheriting from it.
    # name / language changes stop the plan; parent (not read back by the importer) and
    # is_default (moved in the UI) are set at creation only.
    prevent_destroy = true
    ignore_changes  = [parent, is_default]
  }
}

resource "sonarqube_qualityprofile_usergroup_association" "this" {
  for_each     = local.profile_editors
  profile_name = sonarqube_qualityprofile.this[each.value.profile].name
  language     = sonarqube_qualityprofile.this[each.value.profile].language
  group_name   = each.value.group
  login_name   = each.value.user
}

# ---------------------------------------------------------------- instance settings
resource "sonarqube_setting" "this" {
  for_each = var.instance.settings
  key      = each.key
  value    = each.value
  # Settings such as sonar.auth.github.enabled need their secured settings first.
  depends_on = [sonarqube_secured_setting.this]
}

resource "sonarqube_setting" "multi" {
  for_each = var.instance.multi_settings
  key      = each.key
  values   = each.value
}

resource "sonarqube_setting" "fields" {
  for_each     = var.instance.field_settings
  key          = each.key
  field_values = each.value
}

resource "sonarqube_secured_setting" "this" {
  for_each = local.secured_setting_keys
  key      = each.key
  value    = var.secured_settings[each.key]

  lifecycle {
    precondition {
      condition     = contains(keys(var.secured_settings), each.key)
      error_message = "No value for secured setting ${each.key}: set it in TF_VAR_secured_settings (JSON map)."
    }
  }
}

resource "sonarqube_new_code_periods" "instance" {
  count = var.instance.new_code_period == null ? 0 : 1
  type  = var.instance.new_code_period.type
  value = var.instance.new_code_period.value
}

# ---------------------------------------------------------------- GitHub integration
resource "sonarqube_alm_github" "this" {
  for_each       = { for k, v in var.alm : k => v if v.managed }
  key            = each.key
  url            = each.value.url
  app_id         = each.value.app_id
  client_id      = each.value.client_id
  client_secret  = var.alm_secrets[each.key].client_secret
  private_key    = var.alm_secrets[each.key].private_key
  webhook_secret = var.alm_secrets[each.key].webhook_secret
}
