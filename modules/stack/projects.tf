locals {
  projects = {
    for key, p in var.projects : key => merge(p, {
      group_roles = { for group, set in merge(var.conventions.standard_groups, p.group_roles) : group => set if !contains(p.exclude_standard_groups, group) }
      tags        = sort(distinct([for tag in concat(var.conventions.standard_tags, p.tags) : replace(lower(tag), "/[^a-z0-9._+#-]/", "-")]))
    })
  }

  # never listed on the project, so granting them would show as a change in every plan
  unlisted_permissions = { for key, p in var.projects : key => concat(p.visibility == "public" ? ["codeviewer", "user"] : [], ["architectureadmin"]) }

  group_permissions = {
    for key, p in local.projects : key => { for group, set in p.group_roles : group => sort(setsubtract(var.conventions.permission_sets[set], local.unlisted_permissions[key])) }
  }
  user_permissions = {
    for key, p in local.projects : key => { for user, set in p.user_roles : user => sort(setsubtract(var.conventions.permission_sets[set], local.unlisted_permissions[key])) }
  }

  resolved = {
    for key, p in local.projects : key => merge(p, {
      group_permissions = { for group, perms in local.group_permissions[key] : group => perms if length(perms) > 0 }
      user_permissions  = { for user, perms in local.user_permissions[key] : user => perms if length(perms) > 0 }
    })
  }
}

module "project" {
  source   = "../project"
  for_each = local.resolved
  # the associations name their gate and profile as strings
  depends_on = [sonarqube_qualitygate.this, sonarqube_qualityprofile.this]

  config = each.value
}
