locals {
  # Data lives at the repository root: config/ and projects/, the source of truth.
  data_dir    = "${path.root}/../.."
  config_dir  = "${local.data_dir}/config"
  conventions = yamldecode(file("${local.config_dir}/conventions.yaml"))
  instance    = yamldecode(file("${local.config_dir}/instance.yaml"))

  # <folder> => { <file name without .yaml> => decoded file }
  by_file = {
    for d in ["rules", "alm", "applications", "portfolios", "quality_gates"] : d => {
      for f in fileset("${local.config_dir}/${d}", "*.yaml") :
      trimsuffix(f, ".yaml") => yamldecode(file("${local.config_dir}/${d}/${f}"))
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

  # Edition features (SonarSource docs); data for a missing feature is skipped with a warning.
  features = {
    applications = var.edition != "community"
    portfolios   = contains(["enterprise", "datacenter"], var.edition)
    bindings     = var.edition != "community"
  }
}
