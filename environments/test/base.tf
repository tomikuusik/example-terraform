locals {
  base = jsondecode(file("${path.root}/${var.base_file}"))

  defaults = {
    permission_template_name = "Default template"
    standard_tags            = []
    project_key_pattern      = "^[A-Za-z0-9_.:-]+$"
    secured_setting_keys     = []
  }
  map_keys     = ["permission_sets", "standard_groups", "settings", "multi_settings", "field_settings", "alm"]
  base_unknown = sort(tolist(setsubtract(keys(local.base), concat(keys(local.defaults), local.map_keys, ["new_code_period"]))))

  permission_sets = { for k, v in merge(try(local.base.permission_sets, {}), var.permission_sets) : k => v if v != null }
  standard_groups = { for k, v in merge(try(local.base.standard_groups, {}), var.standard_groups) : k => v if v != null }
  settings        = { for k, v in merge(try(local.base.settings, {}), var.settings) : k => v if v != null }
  multi_settings  = { for k, v in merge(try(local.base.multi_settings, {}), var.multi_settings) : k => v if v != null }
  field_settings  = { for k, v in merge(try(local.base.field_settings, {}), var.field_settings) : k => v if v != null }
  alm             = { for k, v in merge(try(local.base.alm, {}), var.alm) : k => v if v != null }

  sonar_host               = var.sonar_host
  permission_template_name = var.permission_template_name != null ? var.permission_template_name : try(local.base.permission_template_name, local.defaults.permission_template_name)
  standard_tags            = var.standard_tags != null ? var.standard_tags : try(local.base.standard_tags, local.defaults.standard_tags)
  project_key_pattern      = var.project_key_pattern != null ? var.project_key_pattern : try(local.base.project_key_pattern, local.defaults.project_key_pattern)
  secured_setting_keys     = var.secured_setting_keys != null ? var.secured_setting_keys : try(local.base.secured_setting_keys, local.defaults.secured_setting_keys)
  new_code_period          = var.new_code_period != null ? (var.new_code_period.type == "NONE" ? null : var.new_code_period) : try({ type = local.base.new_code_period.type, value = try(local.base.new_code_period.value, null) }, null)

  main_host = try(jsondecode(file("${path.root}/../main/terraform.auto.tfvars.json")).sonar_host, null)
}

output "platform_data_checked" {
  description = "true once the base, the host and the gates passed their checks (every root runs them)."
  value       = true

  precondition {
    condition     = length(local.base_unknown) == 0
    error_message = "unknown key in ${var.base_file}: ${join(", ", local.base_unknown)} (a misspelled key is dropped; known: ${join(", ", sort(concat(keys(local.defaults), local.map_keys, ["new_code_period"])))})"
  }
  precondition {
    condition     = var.sonar_host != null
    error_message = "sonar_host is not set: every root sets its own host in its terraform.auto.tfvars.json (the base holds none)"
  }
  precondition {
    condition     = basename(abspath(path.root)) == "main" || var.sonar_host != local.main_host
    error_message = "sonar_host ${var.sonar_host == null ? "(unset)" : var.sonar_host} is main's: only environments/main targets main's instance"
  }
  precondition {
    condition     = length([for g in module.gates.all : g if g.is_default]) <= 1
    error_message = "more than one default gate (is_default = true): ${join(", ", [for m, g in module.gates.all : m if g.is_default])}; the instance has one"
  }
}
