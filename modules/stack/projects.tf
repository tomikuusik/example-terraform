# ⑤ PROJECTS: one modules/project per resolved project, as modules/data resolved it.
module "project" {
  source   = "../project"
  for_each = var.projects
  # New projects get the template's grants at creation, bindings need their integration, associations
  # their gate and profile: var.permission_template and var.alm_keys are modules/platform outputs that
  # wait for the template and the integrations.
  depends_on = [var.permission_template, var.alm_keys, sonarqube_qualitygate.this, sonarqube_qualityprofile.this]

  # Attributes the module's types do not have (team, file, group_roles, ...) are dropped by the conversion.
  config = each.value
}
