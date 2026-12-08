# The platform data: environments/base.tfvars.json with this root's variables (terraform.auto.tfvars.json) over it.
# Maps merge by key (this root wins, null removes the key); any other variable: this root's value when set.
# The same file in every root (a pre-commit hook checks it); src/sonar_iac/platform.py merges the same way.
locals {
  base = jsondecode(file("${path.root}/../base.tfvars.json"))

  permission_sets = { for k, v in merge(try(local.base.permission_sets, {}), var.permission_sets) : k => v if v != null }
  standard_groups = { for k, v in merge(try(local.base.standard_groups, {}), var.standard_groups) : k => v if v != null }
  settings        = { for k, v in merge(try(local.base.settings, {}), var.settings) : k => v if v != null }
  multi_settings  = { for k, v in merge(try(local.base.multi_settings, {}), var.multi_settings) : k => v if v != null }
  field_settings  = { for k, v in merge(try(local.base.field_settings, {}), var.field_settings) : k => v if v != null }
  alm             = { for k, v in merge(try(local.base.alm, {}), var.alm) : k => v if v != null }

  sonar_host               = var.sonar_host != null ? var.sonar_host : try(local.base.sonar_host, null)
  permission_template_name = var.permission_template_name != null ? var.permission_template_name : try(local.base.permission_template_name, "Default template")
  standard_tags            = var.standard_tags != null ? var.standard_tags : try(local.base.standard_tags, [])
  project_key_pattern      = var.project_key_pattern != null ? var.project_key_pattern : try(local.base.project_key_pattern, "^[A-Za-z0-9_.:-]+$")
  secured_setting_keys     = var.secured_setting_keys != null ? var.secured_setting_keys : try(local.base.secured_setting_keys, [])
  # Rebuilt: the base's object may lack value, and a conditional needs one type.
  new_code_period = var.new_code_period != null ? var.new_code_period : try({ type = local.base.new_code_period.type, value = try(local.base.new_code_period.value, null) }, null)
}
