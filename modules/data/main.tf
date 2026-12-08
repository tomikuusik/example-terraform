locals {
  # Quality gates and profiles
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
  # rules relative to the parent: activate (with severity / params where not the rule's default), deactivate
  rule_activations = merge([
    for profile, p in local.profiles : {
      for rule, a in try(p.rules.activate, {}) : "${profile}|${rule}" => {
        profile = profile, rule = rule, severity = try(a.severity, null), params = try(a.params, {})
      }
    }
  ]...)
  rule_deactivations = merge([
    for profile, p in local.profiles : { for rule in try(p.rules.deactivate, []) : "${profile}|${rule}" => { profile = profile, rule = rule } }
  ]...)
  default_gates = [for g in local.gates : g if try(g.is_default, false)]

  # Projects: the files merged by precedence, checked
  project_dirs = concat(["${var.data_dir}/projects"], var.extra_projects_dirs)

  team_files = merge([
    for dir in local.project_dirs : { for f in fileset(dir, "*/_team.yml") : "${dir}/${dirname(f)}" => yamldecode(file("${dir}/${f}")) }
  ]...)
  project_files = flatten([
    for dir in local.project_dirs : [for f in fileset(dir, "*/*.yaml") : merge(yamldecode(file("${dir}/${f}")), { _dir = dir, _file = f })]
  ])
  files_by_key = { for f in local.project_files : f.key => f... }

  duplicate_keys    = { for key, files in local.files_by_key : key => [for f in files : "${f._dir}/${f._file}"] if length(files) > 1 }
  unknown_selectors = [for key in concat(var.exclude_projects, keys(var.project_overrides)) : key if !contains(keys(local.files_by_key), key)]

  layers = {
    for key, files in local.files_by_key : key => [
      lookup(local.team_files, "${files[0]._dir}/${dirname(files[0]._file)}", {}),
      files[0],
      lookup(var.project_overrides, key, {}),
    ] if !contains(var.exclude_projects, key)
  }
  merged = { for key, layers in local.layers : key => merge(layers...) }

  property_tag_prefixes = { sof_code = "sof-", service_id = "service-" }
  property_tags = {
    for key, m in local.merged : key => [for field, prefix in local.property_tag_prefixes : "${prefix}${m[field]}" if lookup(m, field, null) != null]
  }

  projects = {
    for key, layers in local.layers : key => {
      key                     = key
      name                    = local.merged[key].name
      team                    = dirname(layers[1]._file)
      file                    = layers[1]._file
      sof_code                = lookup(local.merged[key], "sof_code", null)
      service_id              = lookup(local.merged[key], "service_id", null)
      visibility              = lookup(local.merged[key], "visibility", "private")
      quality_gate            = lookup(local.merged[key], "quality_gate", null)
      main_branch             = lookup(local.merged[key], "main_branch", null)
      new_code_period         = lookup(local.merged[key], "new_code_period", null)
      binding                 = lookup(local.merged[key], "binding", null)
      quality_profiles        = merge([for l in layers : lookup(l, "quality_profiles", {})]...)
      settings                = merge([for l in layers : lookup(l, "settings", {})]...)
      multi_settings          = merge([for l in layers : lookup(l, "multi_settings", {})]...)
      field_settings          = merge([for l in layers : lookup(l, "field_settings", {})]...)
      group_roles             = merge([for l in layers : lookup(l, "group_roles", {})]...)
      user_roles              = merge([for l in layers : lookup(l, "user_roles", {})]...)
      links                   = merge([for l in layers : lookup(l, "links", {})]...)
      tags                    = distinct(flatten(concat([for l in layers : lookup(l, "tags", [])], local.property_tags[key])))
      exclude_standard_groups = distinct(flatten([for l in layers : lookup(l, "exclude_standard_groups", [])]))
    }
  }

  resolved = {
    for key, p in local.projects : key => merge(p, {
      quality_gate     = p.quality_gate == null ? null : try(local.gates[p.quality_gate].name, p.quality_gate)
      quality_profiles = { for lang, slug in p.quality_profiles : lang => try(local.profiles["${lang}/${slug}"].name, slug) }
    })
  }

  unknown_refs = flatten([
    for key, p in local.projects : concat(
      p.quality_gate == null || contains(keys(local.gates), coalesce(p.quality_gate, "-")) ? [] : ["${key}: unknown quality_gate '${p.quality_gate}'"],
      [for lang, slug in p.quality_profiles : "${key}: unknown quality profile '${lang}: ${slug}'" if !contains(keys(lookup(local.quality_profiles, lang, {})), slug)],
    )
  ])

  new_code_period_types = ["SPECIFIC_ANALYSIS", "PREVIOUS_VERSION", "NUMBER_OF_DAYS", "REFERENCE_BRANCH"]
  setting_keys          = { for key, p in local.projects : key => concat(keys(p.settings), keys(p.multi_settings), keys(p.field_settings)) }
  invalid = flatten([
    for key, p in local.projects : concat(
      contains(["public", "private"], p.visibility) ? [] : ["${key}: visibility must be 'public' or 'private'"],
      contains(local.new_code_period_types, try(p.new_code_period.type, "PREVIOUS_VERSION")) ? [] : ["${key}: new_code_period.type must be one of ${join(", ", local.new_code_period_types)}"],
      [for s in local.setting_keys[key] : "${key}: setting '${s}' must start with 'sonar.'" if !startswith(s, "sonar.")],
      length(local.setting_keys[key]) == length(distinct(local.setting_keys[key])) ? [] : ["${key}: a setting key may be in only one of settings, multi_settings, field_settings"],
    )
  ])

  override_fields = [
    "name", "sof_code", "service_id", "visibility", "quality_gate", "quality_profiles", "tags", "group_roles", "user_roles",
    "exclude_standard_groups", "settings", "multi_settings", "field_settings", "links", "main_branch", "new_code_period", "binding",
  ]

  # Applications and portfolios
  view_files = {
    for kind in ["applications", "portfolios"] : kind => {
      for f in fileset("${var.data_dir}/${kind}", "*.yaml") : trimsuffix(f, ".yaml") => yamldecode(file("${var.data_dir}/${kind}/${f}"))
    }
  }
  views = {
    for kind, by_key in local.view_files : kind => {
      for key, view in by_key : key => merge(view, { projects = [for p in try(view.projects, []) : p if !contains(var.exclude_projects, p)] })
    }
  }
}
