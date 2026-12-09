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
  for_each      = var.standard_groups
  template_name = sonarqube_permission_template.default.name
  group_name    = each.key
  permissions   = var.permission_sets[each.value]
  depends_on    = [var.after]
}

resource "sonarqube_setting" "this" {
  for_each   = var.settings
  key        = each.key
  value      = each.value
  depends_on = [sonarqube_secured_setting.this]
}

resource "sonarqube_setting" "multi" {
  for_each = var.multi_settings
  key      = each.key
  values   = each.value
}

resource "sonarqube_setting" "fields" {
  for_each     = var.field_settings
  key          = each.key
  field_values = each.value
}

resource "sonarqube_secured_setting" "this" {
  for_each = toset(var.secured_setting_keys)
  key      = each.key
  value    = var.secured_settings[each.key]

  lifecycle {
    precondition {
      condition     = contains(keys(var.secured_settings), each.key)
      error_message = "No value for secured setting ${each.key}: set it in secured_settings (TF_VAR_secured_settings or secrets.enc.json)."
    }
  }
}

resource "sonarqube_new_code_periods" "instance" {
  count = var.new_code_period == null ? 0 : 1
  type  = var.new_code_period.type
  value = var.new_code_period.value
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

  lifecycle {
    precondition {
      condition     = contains(keys(var.alm_secrets), each.key)
      error_message = "No secrets for GitHub integration ${each.key}: set them in alm_secrets (TF_VAR_alm_secrets or secrets.enc.json)."
    }
  }
}
