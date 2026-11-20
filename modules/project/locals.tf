locals {
  # Standard groups arrive through group_roles (factory data_merges); a project may opt out of some.
  group_roles = {
    for group, set in var.config.group_roles : group => set
    if !contains(var.config.exclude_standard_groups, group)
  }
  # Everyone has these on a public project and SonarQube does not list them there: granting them
  # would show as a change in every plan. A grant left empty is not managed.
  implicit = var.config.visibility == "public" ? ["codeviewer", "user"] : []
  group_permissions = {
    for group, set in local.group_roles : group => sort(setsubtract(lookup(var.conventions.permission_sets, set, []), local.implicit))
  }
  user_permissions = {
    for login, set in var.config.user_roles : login => sort(setsubtract(lookup(var.conventions.permission_sets, set, []), local.implicit))
  }
}
