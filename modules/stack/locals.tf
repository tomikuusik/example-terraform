locals {
  # Gates, profiles and views are YAML files under <data_dir>/config, projects under <data_dir>/projects.
  config_dir = "${var.data_dir}/config"

  # <folder> => { <file name without .yaml> => decoded file }
  by_file = {
    for d in ["applications", "portfolios", "quality_gates"] : d => {
      for f in fileset("${local.config_dir}/${d}", "*.yaml") :
      trimsuffix(f, ".yaml") => yamldecode(file("${local.config_dir}/${d}/${f}"))
    }
  }
  # Views without the projects this environment excludes; any other unknown key still fails in modules/views.
  views = {
    for d in ["applications", "portfolios"] : d => {
      for k, v in local.by_file[d] : k => merge(v, { projects = [for p in try(v.projects, []) : p if !contains(var.exclude_projects, p)] })
    }
  }
  # language folder => slug => profile
  quality_profiles = {
    for lang in distinct([for f in fileset("${local.config_dir}/quality_profiles", "*/*.yaml") : dirname(f)]) :
    lang => {
      for f in fileset("${local.config_dir}/quality_profiles/${lang}", "*.yaml") :
      trimsuffix(f, ".yaml") => yamldecode(file("${local.config_dir}/quality_profiles/${lang}/${f}"))
    }
  }

  # The environment's overlay on the platform data: maps merge key by key (a null value removes
  # the key), lists and scalars replace. Conventions are never overlaid.
  base = var.platform.instance
  ov   = var.overlay.instance
  instance = {
    settings         = { for k, v in merge(try(local.base.settings, {}), local.ov.settings) : k => v if v != null }
    multi_settings   = { for k, v in merge(try(local.base.multi_settings, {}), local.ov.multi_settings) : k => v if v != null }
    field_settings   = { for k, v in merge(try(local.base.field_settings, {}), local.ov.field_settings) : k => v if v != null }
    secured_settings = local.ov.secured_settings != null ? local.ov.secured_settings : try(local.base.secured_settings, [])
    new_code_period  = local.ov.new_code_period != null ? local.ov.new_code_period : try(local.base.new_code_period, null)
  }
  alm = { for k, v in merge(var.platform.alm, var.overlay.alm) : k => v if v != null }

  # Edition features (SonarSource docs); data for a missing feature is skipped with a warning.
  features = {
    applications = var.edition != "community"
    portfolios   = contains(["enterprise", "datacenter"], var.edition)
    bindings     = var.edition != "community"
  }
}
