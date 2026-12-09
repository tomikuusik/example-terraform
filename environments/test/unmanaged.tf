module "unmanaged" {
  source     = "../../modules/unmanaged"
  depends_on = [module.platform, module.gates]
  projects   = var.unmanaged
  rules      = local.unmanaged_rules
}

locals {
  view_projects = merge({ for k in module.unmanaged.keys : k => k }, local.projects)
}

import {
  for_each = var.unmanaged
  to       = module.unmanaged.sonarqube_project.this[each.key]
  id       = "${each.key}?retrieve_badge_token=false"
}

output "unmanaged_checked" {
  description = "true once no project is both in the catch-all and in a team folder."
  value       = true

  precondition {
    condition     = length(setintersection(keys(var.unmanaged), keys(local.projects))) == 0
    error_message = "in unmanaged and in a team folder: ${join(", ", sort(setintersection(keys(var.unmanaged), keys(local.projects))))}; run `mise run folders`: it drops them from unmanaged.auto.tfvars.json and moves them"
  }
}
