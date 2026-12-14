module "unmanaged" {
  source     = "../../modules/unmanaged"
  projects   = var.unmanaged
  rules      = local.unmanaged_rules
  depends_on = [module.platform, module.gates]
}

locals {
  view_projects = merge({ for k in module.unmanaged.keys : k => k }, local.projects)
}

import {
  for_each = var.unmanaged
  to       = module.unmanaged.sonarqube_project.this[each.key]
  id       = "${each.key}?retrieve_badge_token=false"
}
