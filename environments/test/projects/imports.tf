# An object is imported when it is both in var.adopt (it exists on this instance) and in the data.
# The rest of var.adopt is ignored; an object in the data only is created.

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

import {
  for_each = setintersection(var.adopt.portfolios, keys(local.portfolios))

  to = module.portfolio[each.key].sonarqube_portfolio.this
  id = each.key
}
