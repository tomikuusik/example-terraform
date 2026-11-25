locals {
  gates = {
    for f in fileset("${var.data_dir}/quality_gates", "*.yaml") :
    trimsuffix(f, ".yaml") => yamldecode(file("${var.data_dir}/quality_gates/${f}"))
  }
  quality_profiles = {
    for lang in distinct([for f in fileset("${var.data_dir}/quality_profiles", "*/*.yaml") : dirname(f)]) : lang => {
      for f in fileset("${var.data_dir}/quality_profiles/${lang}", "*.yaml") :
      trimsuffix(f, ".yaml") => yamldecode(file("${var.data_dir}/quality_profiles/${lang}/${f}"))
    }
  }
  profiles = merge([
    for lang, by_slug in local.quality_profiles : { for slug, p in by_slug : "${lang}/${slug}" => p }
  ]...)
  profile_editors = merge([
    for profile, p in local.profiles : merge(
      { for group in try(p.editors.groups, []) : "${profile}|group:${group}" => { profile = profile, group = group, user = null } },
      { for user in try(p.editors.users, []) : "${profile}|user:${user}" => { profile = profile, group = null, user = user } },
    )
  ]...)
  default_gates = [for g in local.gates : g if try(g.is_default, false)]
}

output "gates" {
  description = "Gate slug => gate."
  value       = local.gates

  precondition {
    condition     = length(local.default_gates) <= 1
    error_message = "At most one quality gate may have is_default: true."
  }
}

output "profiles" {
  description = "\"<language>/<slug>\" => profile."
  value       = local.profiles
}

output "profile_editors" {
  description = "\"<profile>|<group:|user:><name>\" => { profile, group, user }."
  value       = local.profile_editors
}
