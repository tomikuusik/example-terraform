locals {
  profiles = merge([
    for lang, by_slug in var.quality_profiles : { for slug, p in by_slug : "${lang}/${slug}" => p }
  ]...)

  # "<profile key>|<rule>" => {...} - flattened rule activations / deactivations per profile.
  rule_activations = merge([
    for pk, p in local.profiles : { for rule, a in p.rules.activate : "${pk}|${rule}" => merge(a, { profile = pk, rule = rule }) }
  ]...)
  rule_deactivations = merge([
    for pk, p in local.profiles : { for rule in p.rules.deactivate : "${pk}|${rule}" => { profile = pk, rule = rule } }
  ]...)

  # "<gate|profile>|<group:|user:><name>" => {...} - who may edit a gate / profile besides admins.
  gate_editors = merge([
    for slug, g in var.quality_gates : merge(
      { for x in g.editors.groups : "${slug}|group:${x}" => { gate = slug, group = x, user = null } },
      { for x in g.editors.users : "${slug}|user:${x}" => { gate = slug, group = null, user = x } },
    )
  ]...)
  profile_editors = merge([
    for pk, p in local.profiles : merge(
      { for x in p.editors.groups : "${pk}|group:${x}" => { profile = pk, group = x, user = null } },
      { for x in p.editors.users : "${pk}|user:${x}" => { profile = pk, group = null, user = x } },
    )
  ]...)

  # Secret values are sensitive, their keys are not (for_each needs known, non-sensitive keys).
  secured_setting_keys = toset(var.instance.secured_settings)

  # Custom rule keys as activations reference them: "<language>:<custom key>".
  custom_rule_keys = [for k, r in var.custom_rules : "${split(":", r.template_key)[0]}:${k}"]
}
