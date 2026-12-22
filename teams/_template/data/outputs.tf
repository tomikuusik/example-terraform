locals {
  generated = [for file in fileset("${path.module}/generated", "*.json") : jsondecode(file("${path.module}/generated/${file}"))]

  projects = merge(
    { for project in local.generated : project.key => { for name, value in project : name => value if name != "key" } },
    local.custom,
  )
}

module "schema" {
  source = "../../../data/schema/projects"

  projects = local.projects
  raw      = local.projects
}

output "projects" {
  description = "Project key => project of this team: one file of generated/ each, then the entries of custom.tf, which win."
  value       = module.schema.projects
}
