locals {
  config_dir  = "${path.root}/../../config"
  conventions = yamldecode(file("${local.config_dir}/conventions.yaml"))

  # DEMO ONLY: create every group a _team.yml grants to (a real instance gets them from AD/SCIM).
  team_groups = distinct(flatten([
    for f in fileset("${path.root}/../../projects", "*/_team.yml") :
    keys(lookup(yamldecode(file("${path.root}/../../projects/${f}")), "group_roles", {}))
  ]))

  instance = yamldecode(file("${local.config_dir}/instance.yaml"))
  # <folder> => { <file name without .yaml> => decoded file }
  by_file = {
    for d in ["rules", "alm", "applications", "portfolios"] : d => {
      for f in fileset("${local.config_dir}/${d}", "*.yaml") :
      trimsuffix(f, ".yaml") => yamldecode(file("${local.config_dir}/${d}/${f}"))
    }
  }

  # Edition features (SonarSource docs); data for a missing feature is skipped with a warning (checks below).
  features = {
    applications = var.edition != "community"
    portfolios   = contains(["enterprise", "datacenter"], var.edition)
    bindings     = var.edition != "community"
  }

  quality_gates = {
    for f in fileset("${local.config_dir}/quality_gates", "*.yaml") :
    trimsuffix(f, ".yaml") => yamldecode(file("${local.config_dir}/quality_gates/${f}"))
  }
  # language folder => slug => profile
  quality_profiles = {
    for lang in distinct([for f in fileset("${local.config_dir}/quality_profiles", "*/*.yaml") : dirname(f)]) :
    lang => {
      for f in fileset("${local.config_dir}/quality_profiles/${lang}", "*.yaml") :
      trimsuffix(f, ".yaml") => yamldecode(file("${local.config_dir}/quality_profiles/${lang}/${f}"))
    }
  }
}

module "platform" {
  source = "../../modules/platform"

  conventions       = local.conventions
  quality_gates     = local.quality_gates
  quality_profiles  = local.quality_profiles
  instance          = local.instance
  instance_settings = var.instance_settings
  secured_settings  = var.secured_settings
  custom_rules      = local.by_file.rules
  alm               = local.by_file.alm
  alm_secrets       = var.alm_secrets
  demo_groups       = distinct(concat(var.demo_groups, local.team_groups))
  demo_users        = var.demo_users

  demo_service_account = var.demo_service_account
}

module "project_factory" {
  source = "../../modules/project-factory"

  data_path   = "${path.root}/../../projects"
  conventions = module.platform.conventions

  data_defaults = { quality_gate = "acme-default" }
  data_merges = {
    tags        = local.conventions.standard_tags
    group_roles = local.conventions.standard_groups
  }
  data_overrides = { visibility = "private" }

  quality_gate_names    = module.platform.quality_gate_names
  quality_profile_names = module.platform.quality_profile_names
  alm_types             = module.platform.alm_types
  bindings_enabled      = local.features.bindings
}

module "views" {
  source = "../../modules/views"

  enabled      = { applications = local.features.applications, portfolios = local.features.portfolios }
  projects     = module.project_factory.projects
  applications = local.by_file.applications
  portfolios   = local.by_file.portfolios
}

# Plugins need a server restart after installing, which the provider cannot do: `mise run
# sonar:bootstrap` installs config/instance.yaml plugins + restarts, and OpenTofu imports them.
import {
  for_each = toset(lookup(local.instance, "plugins", []))
  to       = module.platform.sonarqube_plugin.this[each.key]
  id       = each.key
}

# Warnings (not errors) when data exists that this edition cannot apply.
check "edition_features" {
  assert {
    condition     = local.features.applications || length(local.by_file.applications) == 0
    error_message = "edition = ${var.edition}: config/applications/ (${join(", ", keys(local.by_file.applications))}) is skipped - applications need Developer edition or above."
  }
  assert {
    condition     = local.features.portfolios || length(local.by_file.portfolios) == 0
    error_message = "edition = ${var.edition}: config/portfolios/ (${join(", ", keys(local.by_file.portfolios))}) is skipped - portfolios need Enterprise edition or above."
  }
  assert {
    condition     = length(module.project_factory.skipped_bindings) == 0
    error_message = "edition = ${var.edition}: repository bindings of ${join(", ", module.project_factory.skipped_bindings)} are skipped - bindings need Developer edition or above."
  }
}
