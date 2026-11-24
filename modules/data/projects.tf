# Projects: projects/<team>/_team.yml and <KEY>.yaml (+ extra_projects_dirs), with the precedence
# conventions -> _team.yml -> project file -> project_overrides, resolved to what modules/project
# creates: permission sets become permissions, gate and profile slugs become names.
locals {
  project_dirs = concat(["${var.data_dir}/projects"], var.extra_projects_dirs)
  # "<projects dir>/<team>" => _team.yml
  teams = merge([
    for d in local.project_dirs : { for f in fileset(d, "*/_team.yml") : "${d}/${dirname(f)}" => yamldecode(file("${d}/${f}")) }
  ]...)
  # Grouped with "..." so duplicate keys don't crash here; they are reported by the output precondition.
  files_by_key = {
    for pf in flatten([for d in local.project_dirs : [for f in fileset(d, "*/*.yaml") : { d = d, f = f }]]) :
    yamldecode(file("${pf.d}/${pf.f}")).key => merge(yamldecode(file("${pf.d}/${pf.f}")), { _file = pf.f, _dir = pf.d })...
  }
  duplicate_keys = { for k, v in local.files_by_key : k => [for p in v : "${p._dir}/${p._file}"] if length(v) > 1 }
  unknown_selectors = [
    for k in concat(var.exclude_projects, keys(var.project_overrides)) : k if !contains(keys(local.files_by_key), k)
  ]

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
      # Standard groups are the lowest layer; a project may adjust them (or drop some, below).
      group_roles = merge(var.conventions.standard_groups, [for x in l : lookup(x, "group_roles", {})]...)
      # Tags: standard + every layer + property tags, lower-cased, de-duplicated, sorted.
      tags = sort(distinct([
        for t in flatten(concat(
          var.conventions.standard_tags,
          [for x in l : lookup(x, "tags", [])],
          [for prop, prefix in local.property_tag_prefixes : "${prefix}${lookup(merge(l...), prop, "")}" if lookup(merge(l...), prop, null) != null],
        )) : replace(lower(t), "/[^a-z0-9._+#-]/", "-")
      ]))
      exclude_standard_groups = distinct(flatten([for x in l : lookup(x, "exclude_standard_groups", [])]))
    }
  }

  # What modules/project creates. SonarQube does not list some permissions on a project, so granting
  # them would show as a change in every plan: codeviewer / user are implicit for everyone on a public
  # project, architectureadmin is never listed (it stays as the permission template set it). A grant
  # left empty is not managed.
  resolved = {
    for key, p in local.projects : key => merge(p, {
      group_roles = { for g, set in p.group_roles : g => set if !contains(p.exclude_standard_groups, g) }
      group_permissions = { for g, perms in {
        for g, set in p.group_roles : g => sort(setsubtract(lookup(var.conventions.permission_sets, set, []), local.unlisted[key]))
        if !contains(p.exclude_standard_groups, g)
      } : g => perms if length(perms) > 0 }
      user_permissions = { for u, perms in {
        for u, set in p.user_roles : u => sort(setsubtract(lookup(var.conventions.permission_sets, set, []), local.unlisted[key]))
      } : u => perms if length(perms) > 0 }
      quality_gate     = p.quality_gate == null ? null : try(local.gates[p.quality_gate].name, p.quality_gate)
      quality_profiles = { for lang, slug in p.quality_profiles : lang => try(local.profiles["${lang}/${slug}"].name, slug) }
    })
  }
  unlisted = { for key, p in local.projects : key => concat(p.visibility == "public" ? ["codeviewer", "user"] : [], ["architectureadmin"]) }

  # References to the other domains (quality.tf, the platform's alm) and values the API would refuse.
  unknown_refs = flatten([
    for key, p in local.projects : concat(
      p.quality_gate == null || contains(keys(local.gates), coalesce(p.quality_gate, "-")) ? [] : ["${key}: unknown quality_gate '${p.quality_gate}'"],
      [for lang, slug in p.quality_profiles : "${key}: unknown quality profile '${lang}: ${slug}'" if !contains(keys(lookup(local.quality_profiles, lang, {})), slug)],
      p.binding == null || contains(keys(var.alm), try(p.binding.alm, "-")) ? [] : ["${key}: unknown binding.alm '${try(p.binding.alm, "")}' (see modules/defaults/variables.tf, alm)"],
    )
  ])
  invalid = flatten([
    for key, p in local.projects : concat(
      can(regex(var.conventions.project_key_pattern, key)) ? [] : ["${key}: key does not match project_key_pattern ${var.conventions.project_key_pattern}"],
      [for s in distinct(concat(values(p.group_roles), values(p.user_roles))) : "${key}: unknown permission set '${s}' (known: ${join(", ", keys(var.conventions.permission_sets))})" if !contains(keys(var.conventions.permission_sets), s)],
      [for g in p.exclude_standard_groups : "${key}: exclude_standard_groups lists '${g}', not a standard group" if !contains(keys(var.conventions.standard_groups), g)],
      contains(["public", "private"], p.visibility) ? [] : ["${key}: visibility must be 'public' or 'private'"],
      contains(["SPECIFIC_ANALYSIS", "PREVIOUS_VERSION", "NUMBER_OF_DAYS", "REFERENCE_BRANCH"], try(p.new_code_period.type, "PREVIOUS_VERSION")) ? [] : ["${key}: new_code_period.type must be SPECIFIC_ANALYSIS, PREVIOUS_VERSION, NUMBER_OF_DAYS or REFERENCE_BRANCH"],
      [for k in concat(keys(p.settings), keys(p.multi_settings), keys(p.field_settings)) : "${key}: setting '${k}' must start with 'sonar.'" if !startswith(k, "sonar.")],
      length(concat(keys(p.settings), keys(p.multi_settings), keys(p.field_settings))) == length(distinct(concat(keys(p.settings), keys(p.multi_settings), keys(p.field_settings)))) ? [] : ["${key}: a setting key may be in only one of settings, multi_settings, field_settings"],
    )
  ])

  # Fields a project file can have (schemas/project.schema.json, minus key and cleanup_exempt).
  override_fields = ["name", "sof_code", "service_id", "visibility", "quality_gate", "quality_profiles", "tags", "group_roles", "user_roles",
  "exclude_standard_groups", "settings", "multi_settings", "field_settings", "links", "main_branch", "new_code_period", "binding"]
}

output "projects" {
  description = "Final config per project: what modules/project creates (permissions, gate and profile names), plus team, file and the merged group_roles."
  value       = local.resolved

  precondition {
    condition     = length(local.duplicate_keys) == 0
    error_message = "Duplicate project keys: ${jsonencode(local.duplicate_keys)}"
  }
  precondition {
    condition     = length(local.unknown_refs) == 0
    error_message = "Unknown references: ${join("; ", local.unknown_refs)}"
  }
  precondition {
    condition     = length(local.invalid) == 0
    error_message = "Invalid project data: ${join("; ", local.invalid)}"
  }
  precondition {
    condition     = length(local.unknown_selectors) == 0
    error_message = "exclude_projects / project_overrides name keys no project file has: ${join(", ", local.unknown_selectors)}."
  }
}
