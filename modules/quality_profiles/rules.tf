# Rules are applied by inheritance depth, top-down: SonarQube copies a rule change of a profile to the profiles
# that inherit from it, so a parent's rules must be in place before a child's. A profile without a managed parent
# has depth 0, its children depth 1, and so on. OpenTofu has no recursion, so the depths are written out.

locals {
  parent = { for key, profile in local.quality_profiles : key => try("${profile.language}/${profile.parent}", "") }

  # "" when the parent is built in, not in the data, or absent.
  managed_parent = { for key, parent in local.parent : key => contains(keys(local.quality_profiles), parent) ? parent : "" }

  depth_0 = [for key, parent in local.managed_parent : key if parent == ""]
  depth_1 = [for key, parent in local.managed_parent : key if contains(local.depth_0, parent)]
  depth_2 = [for key, parent in local.managed_parent : key if contains(local.depth_1, parent)]
  depth_3 = [for key, parent in local.managed_parent : key if contains(local.depth_2, parent)]
  depth_4 = [for key, parent in local.managed_parent : key if contains(local.depth_3, parent)]

  too_deep = setsubtract(keys(local.quality_profiles), concat(local.depth_0, local.depth_1, local.depth_2, local.depth_3, local.depth_4))

  rules = { for key, profile in local.quality_profiles : key => { activate = profile.activate, deactivate = profile.deactivate } }

  # A hash of a profile's rules and of the rules of every profile it inherits from.
  revision_0 = { for key in local.depth_0 : key => sha1(jsonencode(local.rules[key])) }
  revision_1 = { for key in local.depth_1 : key => sha1(jsonencode([local.rules[key], local.revision_0[local.managed_parent[key]]])) }
  revision_2 = { for key in local.depth_2 : key => sha1(jsonencode([local.rules[key], local.revision_1[local.managed_parent[key]]])) }
  revision_3 = { for key in local.depth_3 : key => sha1(jsonencode([local.rules[key], local.revision_2[local.managed_parent[key]]])) }
}

module "rules_depth_0" {
  source   = "./modules/rules"
  for_each = toset(local.depth_0)

  profile_key = sonarqube_qualityprofile.this[each.key].key
  activate    = local.rules[each.key].activate
  deactivate  = local.rules[each.key].deactivate
  ancestors   = ""
}

module "rules_depth_1" {
  source   = "./modules/rules"
  for_each = toset(local.depth_1)

  profile_key = sonarqube_qualityprofile.this[each.key].key
  activate    = local.rules[each.key].activate
  deactivate  = local.rules[each.key].deactivate
  ancestors   = local.revision_0[local.managed_parent[each.key]]

  depends_on = [module.rules_depth_0]
}

module "rules_depth_2" {
  source   = "./modules/rules"
  for_each = toset(local.depth_2)

  profile_key = sonarqube_qualityprofile.this[each.key].key
  activate    = local.rules[each.key].activate
  deactivate  = local.rules[each.key].deactivate
  ancestors   = local.revision_1[local.managed_parent[each.key]]

  depends_on = [module.rules_depth_1]
}

module "rules_depth_3" {
  source   = "./modules/rules"
  for_each = toset(local.depth_3)

  profile_key = sonarqube_qualityprofile.this[each.key].key
  activate    = local.rules[each.key].activate
  deactivate  = local.rules[each.key].deactivate
  ancestors   = local.revision_2[local.managed_parent[each.key]]

  depends_on = [module.rules_depth_2]
}

module "rules_depth_4" {
  source   = "./modules/rules"
  for_each = toset(local.depth_4)

  profile_key = sonarqube_qualityprofile.this[each.key].key
  activate    = local.rules[each.key].activate
  deactivate  = local.rules[each.key].deactivate
  ancestors   = local.revision_3[local.managed_parent[each.key]]

  depends_on = [module.rules_depth_3]
}
