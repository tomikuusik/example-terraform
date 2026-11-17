locals {
  config_dir  = "${path.root}/../../config"
  conventions = yamldecode(file("${local.config_dir}/conventions.yaml"))

  # DEMO ONLY: create every group a _team.yml grants to (a real instance gets them from AD/SCIM).
  team_groups = distinct(flatten([
    for f in fileset("${path.root}/../../projects", "*/_team.yml") :
    keys(lookup(yamldecode(file("${path.root}/../../projects/${f}")), "group_roles", {}))
  ]))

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
  instance_settings = var.instance_settings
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
}
