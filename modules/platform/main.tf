# The platform data: var.conventions, var.instance and var.alm (conventions.tf, instance.tf, alm.tf; their
# defaults are the data, edited by the platform owners and written by the bootstrap), after this
# environment's overlay: maps merge key by key (a null value removes the key), lists and scalars replace.
# Conventions are never overlaid. The resources: resources.tf.
locals {
  ov = var.overlay.instance
  instance = {
    settings         = { for k, v in merge(var.instance.settings, local.ov.settings) : k => v if v != null }
    multi_settings   = { for k, v in merge(var.instance.multi_settings, local.ov.multi_settings) : k => v if v != null }
    field_settings   = { for k, v in merge(var.instance.field_settings, local.ov.field_settings) : k => v if v != null }
    secured_settings = local.ov.secured_settings != null ? local.ov.secured_settings : var.instance.secured_settings
    new_code_period  = local.ov.new_code_period != null ? local.ov.new_code_period : var.instance.new_code_period
  }
  alm = { for k, v in merge(var.alm, var.overlay.alm) : k => v if v != null }
}
