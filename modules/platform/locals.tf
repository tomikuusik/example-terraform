locals {
  profiles = merge([
    for lang, by_slug in var.quality_profiles : { for slug, p in by_slug : "${lang}/${slug}" => p }
  ]...)

  # "<profile>|<group:|user:><name>" => {...} - who may edit a profile's rules besides admins.
  profile_editors = merge([
    for pk, p in local.profiles : merge(
      { for x in p.editors.groups : "${pk}|group:${x}" => { profile = pk, group = x, user = null } },
      { for x in p.editors.users : "${pk}|user:${x}" => { profile = pk, group = null, user = x } },
    )
  ]...)

  # Secret values are sensitive, their keys are not (for_each needs known, non-sensitive keys).
  secured_setting_keys = toset(var.instance.secured_settings)
}
