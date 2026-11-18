module "platform" {
  source = "../../modules/platform"

  conventions              = local.conventions
  quality_gates            = local.by_file.quality_gates
  quality_profiles         = local.quality_profiles
  instance                 = local.instance
  instance_settings        = var.instance_settings
  secured_settings         = var.secured_settings
  custom_rules             = local.by_file.rules
  alm                      = local.by_file.alm
  alm_secrets              = var.alm_secrets
  permission_template_name = var.permission_template_name
}

module "project_factory" {
  source = "../../modules/project-factory"

  data_path   = "${local.data_dir}/projects"
  conventions = module.platform.conventions
  data_merges = {
    tags        = local.conventions.standard_tags
    group_roles = local.conventions.standard_groups
  }

  quality_gate_names    = module.platform.quality_gate_names
  quality_profile_names = module.platform.quality_profile_names
  alm_keys              = module.platform.alm_keys
  bindings_enabled      = local.features.bindings
}

module "views" {
  source = "../../modules/views"

  enabled      = { applications = local.features.applications, portfolios = local.features.portfolios }
  projects     = module.project_factory.projects
  applications = local.by_file.applications
  portfolios   = local.by_file.portfolios
}

# Installed plugins exist already - import them instead of installing (that needs a restart).
import {
  for_each = toset(lookup(local.instance, "plugins", []))
  to       = module.platform.sonarqube_plugin.this[each.key]
  id       = each.key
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
