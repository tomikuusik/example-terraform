# The instance-wide resources, from the platform data after the overlay (local.instance, local.alm).
# Groups and users are not created here: they exist already (local, AD, SCIM) and are referenced by name. Not managed on purpose: rules in profiles and
# custom rules (tuned in the UI by admins and profile editors), gate editors (gates are code),
# plugins (part of the server deployment; installing needs a restart).

# ---------------------------------------------------------------- permission template
# Default template = permissions every NEW project gets at creation. The same standard groups
# are also applied to every managed project (modules/stack projects.tf group_roles).
resource "sonarqube_permission_template" "default" {
  name        = var.permission_template_name
  description = "Managed by OpenTofu from modules/platform/conventions.tf"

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
  # Groups an environment creates itself (var.after) must exist first.
  depends_on = [var.after]
}

# ---------------------------------------------------------------- settings
resource "sonarqube_setting" "this" {
  for_each = local.instance.settings
  key      = each.key
  value    = each.value
  # Settings such as sonar.auth.github.enabled need their secured settings first.
  depends_on = [sonarqube_secured_setting.this]
}

resource "sonarqube_setting" "multi" {
  for_each = local.instance.multi_settings
  key      = each.key
  values   = each.value
}

resource "sonarqube_setting" "fields" {
  for_each     = local.instance.field_settings
  key          = each.key
  field_values = each.value
}

resource "sonarqube_secured_setting" "this" {
  for_each = toset(local.instance.secured_settings)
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
  count = local.instance.new_code_period == null ? 0 : 1
  type  = local.instance.new_code_period.type
  value = local.instance.new_code_period.value
}

# ---------------------------------------------------------------- GitHub integration
resource "sonarqube_alm_github" "this" {
  for_each       = { for k, v in local.alm : k => v if v.managed }
  key            = each.key
  url            = each.value.url
  app_id         = each.value.app_id
  client_id      = each.value.client_id
  client_secret  = var.alm_secrets[each.key].client_secret
  private_key    = var.alm_secrets[each.key].private_key
  webhook_secret = var.alm_secrets[each.key].webhook_secret
}
