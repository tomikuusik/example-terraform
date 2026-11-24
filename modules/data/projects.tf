# Projects: <folder path>/<KEY>.yaml under every project root, and the projects of var.folders. Each
# inherits the _defaults of its folders, outermost first; then come the project file and
# project_overrides. The conventions are applied later, in modules/stack.
locals {
  inheritable_fields = [
    "visibility", "quality_gate", "quality_profiles", "tags", "group_roles", "user_roles", "exclude_standard_groups",
    "settings", "multi_settings", "field_settings", "links", "main_branch", "new_code_period", "binding",
  ]
  project_fields   = concat(["name", "sof_code", "service_id"], local.inheritable_fields)
  file_only_fields = ["key", "cleanup_exempt"]

  # Project properties carried as SonarQube tags: "<prefix><value>".
  property_tag_prefixes = { sof_code = "sof-", service_id = "service-" }

  project_files_on_disk = flatten([
    for root in local.project_roots : [
      for file in fileset(root, "*/**/*.yaml") : {
        folder = dirname(file)
        source = "${root}/${file}"
        fields = yamldecode(file("${root}/${file}"))
      }
    ]
  ])
  project_files_in_hcl = flatten([
    for index, folder in var.folders : [
      for key, fields in try(folder.projects, {}) : {
        folder = folder.path
        source = "folders[${index}].projects[\"${key}\"]"
        fields = merge(fields, { key = key })
      }
    ]
  ])
  project_files = concat(local.project_files_on_disk, local.project_files_in_hcl)

  # Grouped, so a key given twice is reported instead of failing here.
  project_files_by_key = { for f in local.project_files : f.fields.key => f... }
  duplicate_keys       = { for key, files in local.project_files_by_key : key => files[*].source if length(files) > 1 }
  unknown_selectors    = [for key in concat(var.exclude_projects, keys(var.project_overrides)) : key if !contains(keys(local.project_files_by_key), key)]

  managed_project_files = { for key, files in local.project_files_by_key : key => files[0] if !contains(var.exclude_projects, key) }

  # "payments/checkout/web" => ["payments", "payments/checkout", "payments/checkout/web"]
  folder_lineage = {
    for key, f in local.managed_project_files : key => [
      for depth in range(1, length(split("/", f.folder)) + 1) : join("/", slice(split("/", f.folder), 0, depth))
    ]
  }
  project_layers = {
    for key, f in local.managed_project_files : key => concat(
      [for path in local.folder_lineage[key] : lookup(local.folder_defaults, path, {})],
      [f.fields, lookup(var.project_overrides, key, {})],
    )
  }
  # Scalars: the last layer that sets a field wins (an explicit null too).
  last_set = { for key, layers in local.project_layers : key => merge(layers...) }

  projects = {
    for key, layers in local.project_layers : key => {
      key        = key
      name       = lookup(local.last_set[key], "name", null)
      folder     = local.managed_project_files[key].folder
      source     = local.managed_project_files[key].source
      sof_code   = lookup(local.last_set[key], "sof_code", null)
      service_id = lookup(local.last_set[key], "service_id", null)

      visibility      = lookup(local.last_set[key], "visibility", "private")
      quality_gate    = lookup(local.last_set[key], "quality_gate", null)
      main_branch     = lookup(local.last_set[key], "main_branch", null)
      new_code_period = lookup(local.last_set[key], "new_code_period", null)
      binding         = lookup(local.last_set[key], "binding", null)

      # Maps: merged key by key, in layer order.
      quality_profiles = merge([for layer in layers : lookup(layer, "quality_profiles", {})]...)
      settings         = merge([for layer in layers : lookup(layer, "settings", {})]...)
      multi_settings   = merge([for layer in layers : lookup(layer, "multi_settings", {})]...)
      field_settings   = merge([for layer in layers : lookup(layer, "field_settings", {})]...)
      group_roles      = merge([for layer in layers : lookup(layer, "group_roles", {})]...)
      user_roles       = merge([for layer in layers : lookup(layer, "user_roles", {})]...)
      links            = merge([for layer in layers : lookup(layer, "links", {})]...)

      # Lists: the union of every layer.
      exclude_standard_groups = distinct(flatten([for layer in layers : lookup(layer, "exclude_standard_groups", [])]))
      tags = distinct(flatten(concat(
        [for layer in layers : lookup(layer, "tags", [])],
        [for property, prefix in local.property_tag_prefixes : "${prefix}${local.last_set[key][property]}" if lookup(local.last_set[key], property, null) != null],
      )))
    }
  }

  resolved_projects = {
    for key, project in local.projects : key => merge(project, {
      quality_gate     = project.quality_gate == null ? null : try(local.gates[project.quality_gate].name, project.quality_gate)
      quality_profiles = { for language, slug in project.quality_profiles : language => try(local.profiles["${language}/${slug}"].name, slug) }
    })
  }

  unknown_references = flatten([
    for key, project in local.projects : concat(
      project.quality_gate == null || contains(keys(local.gates), coalesce(project.quality_gate, "-")) ? [] : ["${key}: unknown quality_gate '${project.quality_gate}'"],
      [for language, slug in project.quality_profiles : "${key}: unknown quality profile '${language}: ${slug}'" if !contains(keys(lookup(local.quality_profiles, language, {})), slug)],
    )
  ])

  setting_keys = { for key, project in local.projects : key => concat(keys(project.settings), keys(project.multi_settings), keys(project.field_settings)) }
  invalid_projects = flatten([
    for key, project in local.projects : concat(
      project.name == null ? ["${key}: name is required"] : [],
      [for field in keys(local.managed_project_files[key].fields) : "${key}: unknown field ${field}" if !contains(concat(local.file_only_fields, local.project_fields), field)],
      contains(["public", "private"], project.visibility) ? [] : ["${key}: visibility must be 'public' or 'private'"],
      contains(["SPECIFIC_ANALYSIS", "PREVIOUS_VERSION", "NUMBER_OF_DAYS", "REFERENCE_BRANCH"], try(project.new_code_period.type, "PREVIOUS_VERSION")) ? [] : ["${key}: new_code_period.type must be SPECIFIC_ANALYSIS, PREVIOUS_VERSION, NUMBER_OF_DAYS or REFERENCE_BRANCH"],
      [for setting in local.setting_keys[key] : "${key}: setting '${setting}' must start with 'sonar.'" if !startswith(setting, "sonar.")],
      length(local.setting_keys[key]) == length(distinct(local.setting_keys[key])) ? [] : ["${key}: a setting key may be in only one of settings, multi_settings, field_settings"],
    )
  ])
}
