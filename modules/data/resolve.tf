# ③ RESOLVE: the environment's overlay, project precedence, standard groups and tags. Pure data:
# references to resources (gate and profile names) are made in modules/stack projects.tf.
locals {
  # The platform data (platform/*.tf), with the defaults of its optional fields.
  conventions = merge({ project_key_pattern = "^\\S+$" }, module.platform.conventions)
  base        = merge({ settings = {}, multi_settings = {}, field_settings = {}, secured_settings = [], new_code_period = null }, module.platform.instance)
  ov          = var.overlay.instance
  # The overlay: maps merge key by key (a null value removes the key), lists and scalars replace.
  # Conventions are never overlaid.
  instance = {
    settings         = { for k, v in merge(local.base.settings, local.ov.settings) : k => v if v != null }
    multi_settings   = { for k, v in merge(local.base.multi_settings, local.ov.multi_settings) : k => v if v != null }
    field_settings   = { for k, v in merge(local.base.field_settings, local.ov.field_settings) : k => v if v != null }
    secured_settings = local.ov.secured_settings != null ? local.ov.secured_settings : local.base.secured_settings
    new_code_period  = local.ov.new_code_period != null ? local.ov.new_code_period : local.base.new_code_period
  }
  alm = {
    for k, v in merge(module.platform.alm, var.overlay.alm) :
    k => merge({ managed = true, url = null, app_id = null, client_id = null }, v) if v != null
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

  # ---------------------------------------------------------------- projects
  duplicate_keys = { for k, v in local.files_by_key : k => [for p in v : "${p._dir}/${p._file}"] if length(v) > 1 }
  unknown_selectors = [
    for k in concat(var.exclude_projects, keys(var.project_overrides)) : k if !contains(keys(local.files_by_key), k)
  ]

  # Precedence: _team.yml -> project file -> project_overrides (+ standard groups and tags).
  layers = {
    for key, files in local.files_by_key :
    key => [lookup(local.teams, "${files[0]._dir}/${dirname(files[0]._file)}", {}), files[0], lookup(var.project_overrides, key, {})]
    if !contains(var.exclude_projects, key)
  }

  # Project properties carried as SonarQube tags: "<prefix><value>", lower-cased, characters
  # SonarQube does not allow in tags replaced by "-".
  property_tag_prefixes = { sof_code = "sof-", service_id = "service-" }

  projects = {
    for key, l in local.layers : key => {
      key        = key
      name       = merge(l...).name
      team       = dirname(l[1]._file)
      file       = l[1]._file
      sof_code   = lookup(merge(l...), "sof_code", null)
      service_id = lookup(merge(l...), "service_id", null)
      # Scalars: the last layer that sets a value wins.
      visibility   = lookup(merge(l...), "visibility", "private")
      quality_gate = lookup(merge(l...), "quality_gate", null)
      # Maps: merged key by key in the same order.
      quality_profiles = merge([for x in l : lookup(x, "quality_profiles", {})]...)
      settings         = merge([for x in l : lookup(x, "settings", {})]...)
      multi_settings   = merge([for x in l : lookup(x, "multi_settings", {})]...)
      field_settings   = merge([for x in l : lookup(x, "field_settings", {})]...)
      user_roles       = merge([for x in l : lookup(x, "user_roles", {})]...)
      links            = merge([for x in l : lookup(x, "links", {})]...)
      main_branch      = lookup(merge(l...), "main_branch", null)
      new_code_period  = lookup(merge(l...), "new_code_period", null)
      binding          = lookup(merge(l...), "binding", null)
      # Standard groups are a base the project may adjust (or drop via exclude_standard_groups).
      group_roles = merge(local.conventions.standard_groups, [for x in l : lookup(x, "group_roles", {})]...)
      # Tags: standard + every layer + property tags, lower-cased, de-duplicated, sorted.
      tags = sort(distinct([
        for t in flatten(concat(
          local.conventions.standard_tags,
          [for x in l : lookup(x, "tags", [])],
          [for prop, prefix in local.property_tag_prefixes : "${prefix}${lookup(merge(l...), prop, "")}" if lookup(merge(l...), prop, null) != null],
        )) : replace(lower(t), "/[^a-z0-9._+#-]/", "-")
      ]))
      exclude_standard_groups = distinct(flatten([for x in l : lookup(x, "exclude_standard_groups", [])]))
    }
  }

  unknown_refs = flatten([
    for key, p in local.projects : concat(
      p.quality_gate == null || contains(keys(local.by_file.quality_gates), coalesce(p.quality_gate, "-")) ? [] : ["${key}: unknown quality_gate '${p.quality_gate}'"],
      [for lang, slug in p.quality_profiles : "${key}: unknown quality profile '${lang}: ${slug}'" if !contains(keys(lookup(local.quality_profiles, lang, {})), slug)],
      p.binding == null || contains(keys(local.alm), try(p.binding.alm, "-")) ? [] : ["${key}: unknown binding.alm '${try(p.binding.alm, "")}' (see platform/alm.tf)"],
    )
  ])

  # Views without the projects this environment excludes; any other unknown key still fails in modules/stack views.tf.
  views = {
    for d in ["applications", "portfolios"] : d => {
      for k, v in local.by_file[d] : k => merge(v, { projects = [for p in try(v.projects, []) : p if !contains(var.exclude_projects, p)] })
    }
  }

  # Fields a project file can have (schemas/project.schema.json, minus key and cleanup_exempt).
  override_fields = ["name", "sof_code", "service_id", "visibility", "quality_gate", "quality_profiles", "tags", "group_roles", "user_roles",
  "exclude_standard_groups", "settings", "multi_settings", "field_settings", "links", "main_branch", "new_code_period", "binding"]
}
