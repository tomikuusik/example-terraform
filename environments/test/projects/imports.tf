import {
  for_each = setintersection(var.adopt.projects, keys(local.projects))

  to = module.project[each.key].sonarqube_project.this
  id = "${each.key}?retrieve_badge_token=false"
}

import {
  for_each = setintersection(var.adopt.applications, keys(local.applications))

  to = module.application[each.key].sonarqube_application.this
  id = each.key
}
