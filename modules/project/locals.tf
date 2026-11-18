locals {
  # Standard groups arrive through group_roles (factory data_merges); a project may opt out of some.
  group_roles = {
    for group, set in var.config.group_roles : group => set
    if !contains(var.config.exclude_standard_groups, group)
  }
}
