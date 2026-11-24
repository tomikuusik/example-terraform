# ⑤ PROJECTS: one modules/project per resolved project. Gate and profile slugs become the names of
# the resources above, which also orders the associations after the gates and profiles.
locals {
  gate_names    = { for slug, g in sonarqube_qualitygate.this : slug => g.name }
  profile_names = { for pk, p in sonarqube_qualityprofile.this : pk => p.name }
}

module "project" {
  source   = "../project"
  for_each = var.data.projects
  # New projects get the template's grants at creation: create them after the template is complete.
  depends_on = [sonarqube_permissions.template, sonarqube_permission_template_default.projects]

  # Attributes the module's types do not have (standard_tags, team, file, ...) are dropped by the conversion.
  conventions = var.data.conventions
  config = merge(each.value, {
    quality_gate     = each.value.quality_gate == null ? null : lookup(local.gate_names, each.value.quality_gate, each.value.quality_gate)
    quality_profiles = { for lang, slug in each.value.quality_profiles : lang => lookup(local.profile_names, "${lang}/${slug}", slug) }
  })
}
