resource "sonarqube_setting" "this" {
  for_each = { for key, setting in var.settings : key => setting if setting != null }

  key          = each.key
  value        = each.value.value
  values       = each.value.values
  field_values = each.value.field_values

  # A switch such as sonar.auth.github.enabled needs its secured settings first.
  depends_on = [sonarqube_secured_setting.this]
}

resource "sonarqube_secured_setting" "this" {
  for_each = var.secured_settings

  key   = each.key
  value = var.secured_setting_values[each.key]

  lifecycle {
    precondition {
      condition     = contains(keys(var.secured_setting_values), each.key)
      error_message = "No value for the secured setting ${each.key}: set it in secured_setting_values (TF_VAR_secured_setting_values)."
    }
  }
}

resource "sonarqube_new_code_periods" "this" {
  for_each = var.new_code_period == null ? {} : { instance = var.new_code_period }

  type  = each.value.type
  value = each.value.value
}
