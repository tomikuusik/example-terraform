locals {
  # Standard groups arrive through group_roles (factory data_merges); a project may opt out of some.
  group_roles = {
    for group, set in var.config.group_roles : group => set
    if !contains(var.config.exclude_standard_groups, group)
  }
  # SonarQube does not list these on a project, so granting them would show as a change in every
  # plan: codeviewer / user are implicit for everyone on a public project, architectureadmin is
  # never listed (it stays as the permission template set it). A grant left empty is not managed.
  unlisted = concat(var.config.visibility == "public" ? ["codeviewer", "user"] : [], ["architectureadmin"])
  group_permissions = {
    for group, set in local.group_roles : group => sort(setsubtract(lookup(var.conventions.permission_sets, set, []), local.unlisted))
  }
  user_permissions = {
    for login, set in var.config.user_roles : login => sort(setsubtract(lookup(var.conventions.permission_sets, set, []), local.unlisted))
  }
}
