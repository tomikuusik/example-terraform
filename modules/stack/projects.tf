# ⑤ PROJECTS: the conventions applied to what the data files set, then one modules/project per project.
locals {
  # Standard groups are the lowest layer of group_roles (a project may change or exclude them), standard
  # tags are added; tags lower-cased, characters SonarQube does not allow replaced by "-".
  projects = {
    for k, p in var.projects : k => merge(p, {
      group_roles = { for g, set in merge(var.conventions.standard_groups, p.group_roles) : g => set if !contains(p.exclude_standard_groups, g) }
      tags        = sort(distinct([for t in concat(var.conventions.standard_tags, p.tags) : replace(lower(t), "/[^a-z0-9._+#-]/", "-")]))
    })
  }

  # Permission sets become permissions. SonarQube does not list some permissions on a project, so granting
  # them would show as a change in every plan: codeviewer / user are implicit for everyone on a public
  # project, architectureadmin is never listed (it stays as the permission template set it). A grant left
  # empty is not managed.
  unlisted = { for k, p in var.projects : k => concat(p.visibility == "public" ? ["codeviewer", "user"] : [], ["architectureadmin"]) }
  resolved = {
    for k, p in local.projects : k => merge(p, {
      group_permissions = { for g, perms in { for g, set in p.group_roles : g => sort(setsubtract(var.conventions.permission_sets[set], local.unlisted[k])) } : g => perms if length(perms) > 0 }
      user_permissions  = { for u, perms in { for u, set in p.user_roles : u => sort(setsubtract(var.conventions.permission_sets[set], local.unlisted[k])) } : u => perms if length(perms) > 0 }
    })
  }
}

module "project" {
  source   = "../project"
  for_each = local.resolved
  # The associations need their gate and profile; the names come as strings from modules/data.
  depends_on = [sonarqube_qualitygate.this, sonarqube_qualityprofile.this]

  # Attributes the module's types do not have (group_roles, user_roles, ...) are dropped by the conversion.
  config = each.value
}
