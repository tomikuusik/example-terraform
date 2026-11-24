# Quality: config/quality_gates/<slug>.yaml and config/quality_profiles/<language>/<slug>.yaml.
locals {
  config_dir = "${var.data_dir}/config"

  gates = {
    for f in fileset("${local.config_dir}/quality_gates", "*.yaml") :
    trimsuffix(f, ".yaml") => yamldecode(file("${local.config_dir}/quality_gates/${f}"))
  }
  # language folder => slug => profile
  quality_profiles = {
    for lang in distinct([for f in fileset("${local.config_dir}/quality_profiles", "*/*.yaml") : dirname(f)]) :
    lang => {
      for f in fileset("${local.config_dir}/quality_profiles/${lang}", "*.yaml") :
      trimsuffix(f, ".yaml") => yamldecode(file("${local.config_dir}/quality_profiles/${lang}/${f}"))
    }
  }
  # "<lang>/<slug>" => profile, and "<profile>|<group:|user:><name>" => who may edit its rules.
  profiles = merge([
    for lang, by_slug in local.quality_profiles : { for slug, p in by_slug : "${lang}/${slug}" => p }
  ]...)
  profile_editors = merge([
    for pk, p in local.profiles : merge(
      { for x in try(p.editors.groups, []) : "${pk}|group:${x}" => { profile = pk, group = x, user = null } },
      { for x in try(p.editors.users, []) : "${pk}|user:${x}" => { profile = pk, group = null, user = x } },
    )
  ]...)
}

output "quality" {
  description = "gates: slug => gate; profiles: \"<language>/<slug>\" => profile; profile_editors: \"<profile>|<group:|user:><name>\" => { profile, group, user }."
  value       = { gates = local.gates, profiles = local.profiles, profile_editors = local.profile_editors }

  precondition {
    # 0 = a built-in gate ("Sonar way") stays the default.
    condition     = length([for g in local.gates : g if try(g.is_default, false)]) <= 1
    error_message = "At most one quality gate may have is_default: true."
  }
}
