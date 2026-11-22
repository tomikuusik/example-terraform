# One SonarQube instance: the platform data (overlaid per environment), gates, profiles,
# projects and views. Each environments/<env> is a thin root calling this module.
module "platform" {
  source = "../platform"

  conventions              = var.platform.conventions
  quality_gates            = local.by_file.quality_gates
  quality_profiles         = local.quality_profiles
  instance                 = local.instance
  secured_settings         = var.secured_settings
  alm                      = local.alm
  alm_secrets              = var.alm_secrets
  permission_template_name = var.permission_template_name
}

module "project_factory" {
  source = "../project-factory"

  data_paths  = concat(["${var.data_dir}/projects"], var.extra_projects_dirs)
  conventions = module.platform.conventions
  data_merges = {
    tags        = var.platform.conventions.standard_tags
    group_roles = var.platform.conventions.standard_groups
  }
  exclude_projects  = var.exclude_projects
  project_overrides = var.project_overrides

  quality_gate_names    = module.platform.quality_gate_names
  quality_profile_names = module.platform.quality_profile_names
  alm_keys              = module.platform.alm_keys
  bindings_enabled      = local.features.bindings
}

module "views" {
  source = "../views"

  enabled      = { applications = local.features.applications, portfolios = local.features.portfolios }
  projects     = module.project_factory.projects
  applications = local.views.applications
  portfolios   = local.views.portfolios
}

check "edition_features" {
  assert {
    condition     = local.features.applications || length(local.by_file.applications) == 0
    error_message = "edition = ${var.edition}: config/applications/ is skipped - applications need Developer edition or above."
  }
  assert {
    condition     = local.features.portfolios || length(local.by_file.portfolios) == 0
    error_message = "edition = ${var.edition}: config/portfolios/ is skipped - portfolios need Enterprise edition or above."
  }
  assert {
    condition     = length(module.project_factory.skipped_bindings) == 0
    error_message = "edition = ${var.edition}: GitHub bindings of ${join(", ", module.project_factory.skipped_bindings)} are skipped - bindings need Developer edition or above."
  }
}

locals {
  # Fields a project file can have (schemas/project.schema.json, minus key and cleanup_exempt).
  override_fields = ["name", "sof_code", "service_id", "visibility", "quality_gate", "quality_profiles", "tags", "group_roles", "user_roles",
  "exclude_standard_groups", "settings", "multi_settings", "field_settings", "links", "main_branch", "new_code_period", "binding"]
}
