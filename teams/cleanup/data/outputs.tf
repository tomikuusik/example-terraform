locals {
  generated = [for file in fileset("${path.module}/generated", "*.json") : jsondecode(file("${path.module}/generated/${file}"))]
  defaults  = merge([for file in fileset(path.module, "defaults.json") : jsondecode(file("${path.module}/${file}"))]...)
}

output "projects" {
  description = "Project key => project of this team: one file of generated/ each, then the entries of custom.tf, which win. What a project does not name comes from defaults.json."
  value = { for key, project in merge(
    { for project in local.generated : project.key => { for name, value in project : name => value if name != "key" } },
    local.custom,
  ) : key => merge(local.defaults, project) }
}
