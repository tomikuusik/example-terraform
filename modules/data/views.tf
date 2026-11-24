# Views: data/applications/<key>.yaml and data/portfolios/<key>.yaml, without the projects this
# environment excludes. Any other unknown project key fails in modules/stack views.tf.
locals {
  views = {
    for d in ["applications", "portfolios"] : d => {
      for f in fileset("${var.data_dir}/${d}", "*.yaml") :
      trimsuffix(f, ".yaml") => merge(yamldecode(file("${var.data_dir}/${d}/${f}")), {
        projects = [for p in try(yamldecode(file("${var.data_dir}/${d}/${f}")).projects, []) : p if !contains(var.exclude_projects, p)]
      })
    }
  }
}

output "views" {
  description = "applications / portfolios => key => decoded file, without excluded projects."
  value       = local.views
}
