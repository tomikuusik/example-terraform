locals {
  # "<data path>/<team>" => _team.yml
  teams = merge([
    for d in var.data_paths : { for f in fileset(d, "*/_team.yml") : "${d}/${dirname(f)}" => yamldecode(file("${d}/${f}")) }
  ]...)

  # Grouped with "..." so duplicate keys don't crash here; they are reported by the output precondition.
  files_by_key = {
    for pf in flatten([for d in var.data_paths : [for f in fileset(d, "*/*.yaml") : { d = d, f = f }]]) :
    yamldecode(file("${pf.d}/${pf.f}")).key => merge(yamldecode(file("${pf.d}/${pf.f}")), { _file = pf.f, _dir = pf.d })...
  }
  duplicate_keys = { for k, v in local.files_by_key : k => [for p in v : "${p._dir}/${p._file}"] if length(v) > 1 }
  unknown_selectors = [
    for k in concat(var.exclude_projects, keys(var.project_overrides)) : k if !contains(keys(local.files_by_key), k)
  ]

  # Precedence: _team.yml -> project file -> project_overrides (+ data_merges).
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
      group_roles      = merge(var.data_merges.group_roles, [for x in l : lookup(x, "group_roles", {})]...)
      # Tags: every layer + data_merges + property tags, lower-cased, de-duplicated, sorted.
      tags = sort(distinct([
        for t in flatten(concat(
          var.data_merges.tags,
          [for x in l : lookup(x, "tags", [])],
          [for prop, prefix in local.property_tag_prefixes : "${prefix}${lookup(merge(l...), prop, "")}" if lookup(merge(l...), prop, null) != null],
        )) : replace(lower(t), "/[^a-z0-9._+#-]/", "-")
      ]))
      exclude_standard_groups = distinct(flatten([for x in l : lookup(x, "exclude_standard_groups", [])]))
    }
  }

  unknown_refs = flatten([
    for key, p in local.projects : concat(
      p.quality_gate == null || contains(keys(var.quality_gate_names), coalesce(p.quality_gate, "-")) ? [] : ["${key}: unknown quality_gate '${p.quality_gate}'"],
      [for lang, slug in p.quality_profiles : "${key}: unknown quality profile '${lang}: ${slug}'" if !contains(keys(lookup(var.quality_profile_names, lang, {})), slug)],
      p.binding == null || contains(var.alm_keys, try(p.binding.alm, "-")) ? [] : ["${key}: unknown binding.alm '${try(p.binding.alm, "")}' (see platform/alm.tf)"],
    )
  ])
}
