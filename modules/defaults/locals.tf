# The platform data after this environment's overlay: maps merge key by key (a null value removes the
# key), lists and scalars replace.
locals {
  oc = var.overlay.conventions
  conventions = {
    permission_sets     = { for k, v in merge(var.conventions.permission_sets, local.oc.permission_sets) : k => v if v != null }
    standard_groups     = { for k, v in merge(var.conventions.standard_groups, local.oc.standard_groups) : k => v if v != null }
    standard_tags       = local.oc.standard_tags != null ? local.oc.standard_tags : var.conventions.standard_tags
    project_key_pattern = local.oc.project_key_pattern != null ? local.oc.project_key_pattern : var.conventions.project_key_pattern
  }
  oi = var.overlay.instance
  instance = {
    settings         = { for k, v in merge(var.instance.settings, local.oi.settings) : k => v if v != null }
    multi_settings   = { for k, v in merge(var.instance.multi_settings, local.oi.multi_settings) : k => v if v != null }
    field_settings   = { for k, v in merge(var.instance.field_settings, local.oi.field_settings) : k => v if v != null }
    secured_settings = local.oi.secured_settings != null ? local.oi.secured_settings : var.instance.secured_settings
    new_code_period  = local.oi.new_code_period != null ? local.oi.new_code_period : var.instance.new_code_period
  }
  alm = { for k, v in merge(var.alm, var.overlay.alm) : k => v if v != null }
}
