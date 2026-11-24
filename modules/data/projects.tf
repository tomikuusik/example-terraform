# Projects: projects/<team>/_team.yml and <KEY>.yaml (+ extra_projects_dirs), with the precedence
# _team.yml -> project file -> project_overrides: only what the files set. Gate and profile slugs become
# names; the conventions (standard groups and tags, permission sets) are applied in modules/stack.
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
      group_roles      = merge([for x in l : lookup(x, "group_roles", {})]...)
      # Tags: every layer + property tags (modules/stack adds the standard tags and normalises them).
      tags = distinct(flatten(concat(
        [for x in l : lookup(x, "tags", [])],
        [for prop, prefix in local.property_tag_prefixes : "${prefix}${lookup(merge(l...), prop, "")}" if lookup(merge(l...), prop, null) != null],
      )))
      exclude_standard_groups = distinct(flatten([for x in l : lookup(x, "exclude_standard_groups", [])]))
    }
  }

  # Gate and profile slugs become the names modules/project associates.
  resolved = {
    for key, p in local.projects : key => merge(p, {
      quality_gate     = p.quality_gate == null ? null : try(local.gates[p.quality_gate].name, p.quality_gate)
      quality_profiles = { for lang, slug in p.quality_profiles : lang => try(local.profiles["${lang}/${slug}"].name, slug) }
    })
  }

  # References to the other data files (quality.tf) and values the API would refuse.
  unknown_refs = flatten([
    for key, p in local.projects : concat(
      p.quality_gate == null || contains(keys(local.gates), coalesce(p.quality_gate, "-")) ? [] : ["${key}: unknown quality_gate '${p.quality_gate}'"],
      [for lang, slug in p.quality_profiles : "${key}: unknown quality profile '${lang}: ${slug}'" if !contains(keys(lookup(local.quality_profiles, lang, {})), slug)],
    )
  ])
  invalid = flatten([
    for key, p in local.projects : concat(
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
  description = "Project key => what its files set, merged (gate and profile names); modules/stack applies the conventions."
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
