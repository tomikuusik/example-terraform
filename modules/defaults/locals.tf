locals {
  conventions_overlay = var.overlay.conventions
  conventions = {
    permission_sets     = { for k, v in merge(var.conventions.permission_sets, local.conventions_overlay.permission_sets) : k => v if v != null }
    standard_groups     = { for k, v in merge(var.conventions.standard_groups, local.conventions_overlay.standard_groups) : k => v if v != null }
    standard_tags       = local.conventions_overlay.standard_tags != null ? local.conventions_overlay.standard_tags : var.conventions.standard_tags
    project_key_pattern = local.conventions_overlay.project_key_pattern != null ? local.conventions_overlay.project_key_pattern : var.conventions.project_key_pattern
  }

  instance_overlay = var.overlay.instance
  instance = {
    settings         = { for k, v in merge(var.instance.settings, local.instance_overlay.settings) : k => v if v != null }
    multi_settings   = { for k, v in merge(var.instance.multi_settings, local.instance_overlay.multi_settings) : k => v if v != null }
    field_settings   = { for k, v in merge(var.instance.field_settings, local.instance_overlay.field_settings) : k => v if v != null }
    secured_settings = local.instance_overlay.secured_settings != null ? local.instance_overlay.secured_settings : var.instance.secured_settings
    new_code_period  = local.instance_overlay.new_code_period != null ? local.instance_overlay.new_code_period : var.instance.new_code_period
  }

  alm = { for k, v in merge(var.alm, var.overlay.alm) : k => v if v != null }
}
