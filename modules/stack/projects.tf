# ⑤ PROJECTS: one modules/project per resolved project, as modules/data resolved it.
module "project" {
  source   = "../project"
  for_each = var.projects
  # The associations need their gate and profile; the names come as strings from modules/data.
  depends_on = [sonarqube_qualitygate.this, sonarqube_qualityprofile.this]

  # Attributes the module's types do not have (team, file, group_roles, ...) are dropped by the conversion.
  config = each.value
}
