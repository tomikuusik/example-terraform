locals {
  template_grants = merge([
    for name, template in var.permission_templates : {
      for group, permissions in template.groups : "${name}/${group}" => { template = name, group = group, permissions = permissions }
    }
  ]...)
}

resource "sonarqube_permission_template" "this" {
  for_each = var.permission_templates

  name                = each.key
  description         = each.value.description
  project_key_pattern = each.value.project_key_pattern
}

resource "sonarqube_permission_template_default" "this" {
  for_each = { for name, template in var.permission_templates : "TRK" => name if template.default }

  template_id = sonarqube_permission_template.this[each.value].id
  qualifier   = each.key
}

resource "sonarqube_permissions" "template" {
  for_each = local.template_grants

  template_name = sonarqube_permission_template.this[each.value.template].name
  group_name    = each.value.group
  permissions   = each.value.permissions
}
