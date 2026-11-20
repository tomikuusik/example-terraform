module "project" {
  source   = "../project"
  for_each = local.projects

  conventions = {
    permission_sets     = var.conventions.permission_sets
    standard_groups     = var.conventions.standard_groups
    project_key_pattern = var.conventions.project_key_pattern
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
    multi_settings          = each.value.multi_settings
    field_settings          = each.value.field_settings
    links                   = each.value.links
    main_branch             = each.value.main_branch
    new_code_period         = each.value.new_code_period
    binding                 = var.bindings_enabled ? each.value.binding : null
  }
}
