# ⑤ PROJECTS: one modules/project per resolved project. Gate and profile slugs become the names of
# the resources above, which also orders the associations after the gates and profiles.
locals {
  gate_names    = { for slug, g in sonarqube_qualitygate.this : slug => g.name }
  profile_names = { for pk, p in sonarqube_qualityprofile.this : pk => p.name }

  # The conventions are the lowest layer: a project's group_roles win over the standard groups (or drop
  # them via exclude_standard_groups), its tags add to the standard tags (normalized as modules/data does).
  projects = {
    for key, p in var.projects : key => merge(p, {
      group_roles = merge(var.conventions.standard_groups, p.group_roles)
      tags        = sort(distinct(concat([for t in var.conventions.standard_tags : replace(lower(t), "/[^a-z0-9._+#-]/", "-")], p.tags)))
    })
  }
}

module "project" {
  source   = "../project"
  for_each = local.projects
  # New projects get the template's grants at creation, and bindings need their integration: both
  # inputs come from modules/platform outputs that wait for those resources.
  depends_on = [var.permission_template, var.alm_keys]

  # Attributes the module's types do not have (standard_tags, team, file, ...) are dropped by the conversion.
  conventions = var.conventions
  config = merge(each.value, {
    quality_gate     = each.value.quality_gate == null ? null : lookup(local.gate_names, each.value.quality_gate, each.value.quality_gate)
    quality_profiles = { for lang, slug in each.value.quality_profiles : lang => lookup(local.profile_names, "${lang}/${slug}", slug) }
  })
}
