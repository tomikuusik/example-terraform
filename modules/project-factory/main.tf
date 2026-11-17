locals {
  teams = {
    for f in fileset(var.data_path, "*/_team.yml") :
    dirname(f) => yamldecode(file("${var.data_path}/${f}"))
  }

  # Grouped with "..." so duplicate keys don't crash here; they are reported by the output precondition.
  files_by_key = {
    for f in fileset(var.data_path, "*/*.yaml") :
    yamldecode(file("${var.data_path}/${f}")).key => merge(yamldecode(file("${var.data_path}/${f}")), { _file = f })...
  }
  duplicate_keys = { for k, v in local.files_by_key : k => [for p in v : p._file] if length(v) > 1 }

  defaults  = { for k, v in var.data_defaults : k => v if v != null }
  overrides = { for k, v in var.data_overrides : k => v if v != null }

  # Precedence: data_defaults -> _team.yml -> project file -> data_overrides (+ data_merges).
  layers = {
    for key, files in local.files_by_key :
    key => [local.defaults, lookup(local.teams, dirname(files[0]._file), {}), files[0], local.overrides]
  }
  projects = {
    for key, l in local.layers : key => {
      key  = key
      name = l[2].name
      team = dirname(l[2]._file)
      file = l[2]._file
      # Scalars: the last layer that sets a value wins.
      visibility   = lookup(merge(l...), "visibility", "private")
      quality_gate = lookup(merge(l...), "quality_gate", null)
      # Maps: merged key by key in the same order.
      quality_profiles = merge([for x in l : lookup(x, "quality_profiles", {})]...)
      settings         = merge([for x in l : lookup(x, "settings", {})]...)
      user_roles       = merge([for x in l : lookup(x, "user_roles", {})]...)
      links            = merge([for x in l : lookup(x, "links", {})]...)
      main_branch      = lookup(merge(l...), "main_branch", null)
      new_code_period  = lookup(merge(l...), "new_code_period", null)
      binding          = lookup(merge(l...), "binding", null)
      group_roles      = merge(var.data_merges.group_roles, [for x in l : lookup(x, "group_roles", {})]...)
      # Tags: every layer + data_merges, lower-cased, de-duplicated, sorted.
      tags = sort(distinct([
        for t in flatten(concat(var.data_merges.tags, [for x in l : lookup(x, "tags", [])])) : lower(t)
      ]))
      exclude_standard_groups = distinct(flatten([for x in l : lookup(x, "exclude_standard_groups", [])]))
    }
  }

  unknown_refs = flatten([
    for key, p in local.projects : concat(
      p.quality_gate == null || contains(keys(var.quality_gate_names), coalesce(p.quality_gate, "-")) ? [] : ["${key}: unknown quality_gate '${p.quality_gate}'"],
      [for lang, slug in p.quality_profiles : "${key}: unknown quality profile '${lang}: ${slug}'" if !contains(keys(lookup(var.quality_profile_names, lang, {})), slug)],
      p.binding == null || contains(keys(var.alm_types), try(p.binding.alm, "-")) ? [] : ["${key}: unknown binding.alm '${try(p.binding.alm, "")}' (see config/alm/)"],
    )
  ])
}

module "project" {
  source   = "../project"
  for_each = local.projects

  conventions = {
    permission_sets = var.conventions.permission_sets
    standard_groups = var.conventions.standard_groups
  }
  config = {
    key                     = each.value.key
    name                    = each.value.name
    visibility              = each.value.visibility
    quality_gate            = each.value.quality_gate == null ? null : lookup(var.quality_gate_names, each.value.quality_gate, each.value.quality_gate)
    quality_profiles        = { for lang, slug in each.value.quality_profiles : lang => lookup(lookup(var.quality_profile_names, lang, {}), slug, slug) }
    tags                    = each.value.tags
    group_roles             = each.value.group_roles
    user_roles              = each.value.user_roles
    exclude_standard_groups = each.value.exclude_standard_groups
    settings                = each.value.settings
    links                   = each.value.links
    main_branch             = each.value.main_branch
    new_code_period         = each.value.new_code_period
    binding = each.value.binding == null || !var.bindings_enabled ? null : merge(each.value.binding, {
      alm_type = lookup(var.alm_types, each.value.binding.alm, "unknown")
    })
  }
}
