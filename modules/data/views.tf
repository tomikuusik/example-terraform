locals {
  view_files = {
    for kind in ["applications", "portfolios"] : kind => {
      for f in fileset("${var.data_dir}/${kind}", "*.yaml") : trimsuffix(f, ".yaml") => yamldecode(file("${var.data_dir}/${kind}/${f}"))
    }
  }
  views = {
    for kind, by_key in local.view_files : kind => {
      for key, view in by_key : key => merge(view, { projects = [for p in try(view.projects, []) : p if !contains(var.exclude_projects, p)] })
    }
  }
}

output "views" {
  description = "applications / portfolios => key => decoded file, without excluded projects."
  value       = local.views
}
