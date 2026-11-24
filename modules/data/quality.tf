# Quality: data/quality_gates/<slug>.yaml and data/quality_profiles/<language>/<slug>.yaml.
locals {
  gates = {
    for f in fileset("${var.data_dir}/quality_gates", "*.yaml") :
    trimsuffix(f, ".yaml") => yamldecode(file("${var.data_dir}/quality_gates/${f}"))
  }
  # language folder => slug => profile
  quality_profiles = {
    for lang in distinct([for f in fileset("${var.data_dir}/quality_profiles", "*/*.yaml") : dirname(f)]) :
    lang => {
      for f in fileset("${var.data_dir}/quality_profiles/${lang}", "*.yaml") :
      trimsuffix(f, ".yaml") => yamldecode(file("${var.data_dir}/quality_profiles/${lang}/${f}"))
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
