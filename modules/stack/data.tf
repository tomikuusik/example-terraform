# ② READ: every data file, decoded. Gates, profiles and views live under <data_dir>/config,
# projects under <data_dir>/projects (+ extra_projects_dirs). Nothing is derived here.
locals {
  config_dir = "${var.data_dir}/config"

  # <folder> => { <file name without .yaml> => decoded file }
  by_file = {
    for d in ["applications", "portfolios", "quality_gates"] : d => {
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
}
