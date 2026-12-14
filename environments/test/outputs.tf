locals {
  prod_host = try(jsondecode(file("${path.root}/../prod/terraform.auto.tfvars.json")).sonar_host, null)
}

output "platform_data_checked" {
  description = "true once the host and the gates passed their checks (every root runs them)."
  value       = true

  precondition {
    condition     = basename(abspath(path.root)) == "prod" || var.sonar_host != local.prod_host
    error_message = "sonar_host ${var.sonar_host} is prod's: only environments/prod targets prod's instance"
  }
  precondition {
    condition     = length([for g in module.gates.all : g if g.is_default]) <= 1
    error_message = "more than one default gate (is_default = true): ${join(", ", [for m, g in module.gates.all : m if g.is_default])}; the instance has one"
  }
}

output "projects_resolved" {
  description = "Project key => what the conventions made of it (tags, permissions)."
  value       = local.resolved
}

output "unmanaged_checked" {
  description = "true once no project is both in the catch-all and in a team folder."
  value       = true

  precondition {
    condition     = length(setintersection(keys(var.unmanaged), keys(local.projects))) == 0
    error_message = "in unmanaged and in a team folder: ${join(", ", sort(setintersection(keys(var.unmanaged), keys(local.projects))))}; run `mise run folders`: it drops them from unmanaged.auto.tfvars.json and moves them"
  }
}
