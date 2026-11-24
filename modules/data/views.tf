# Views: config/applications/<key>.yaml and config/portfolios/<key>.yaml, without the projects this
# environment excludes. Any other unknown project key fails in modules/stack views.tf.
locals {
  views = {
    for d in ["applications", "portfolios"] : d => {
      for f in fileset("${local.config_dir}/${d}", "*.yaml") :
      trimsuffix(f, ".yaml") => merge(yamldecode(file("${local.config_dir}/${d}/${f}")), {
        projects = [for p in try(yamldecode(file("${local.config_dir}/${d}/${f}")).projects, []) : p if !contains(var.exclude_projects, p)]
      })
    }
  }
}

output "views" {
  description = "applications / portfolios => key => decoded file, without excluded projects."
  value       = local.views
}
