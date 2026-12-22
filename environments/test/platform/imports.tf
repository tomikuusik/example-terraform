# An object is imported when it is both in var.adopt (it exists on this instance) and in the data.
# The rest of var.adopt is ignored; an object in the data only is created.

locals {
  quality_profile_names = flatten([for language, profiles in local.quality_profiles : [for name in keys(profiles) : "${language}/${name}"]])
}

import {
  for_each = setintersection(var.adopt.quality_gates, keys(local.quality_gates))

  to = module.platform.sonarqube_qualitygate.this[each.key]
  id = each.key
}

import {
  for_each = { for name, key in var.adopt.quality_profiles : name => key if contains(local.quality_profile_names, name) }

  to = module.platform.sonarqube_qualityprofile.this[each.key]
  id = each.value
}

import {
  for_each = { for name, id in var.adopt.permission_templates : name => id if contains(keys(local.permission_templates), name) }

  to = module.platform.sonarqube_permission_template.this[each.key]
  id = each.value
}
