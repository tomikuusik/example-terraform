resource "sonarqube_permission_template" "default" {
  name        = var.permission_template_name
  description = "Managed by OpenTofu (modules/platform)"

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
  # by name: known at plan time and survives re-creating the template
  template_name = sonarqube_permission_template.default.name
  group_name    = each.key
  permissions   = var.conventions.permission_sets[each.value]
  depends_on    = [var.after]
}

resource "sonarqube_setting" "this" {
  for_each = var.instance.settings
  key      = each.key
  value    = each.value
  # e.g. sonar.auth.github.enabled needs its secured settings first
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
  for_each = toset(var.instance.secured_settings)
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
