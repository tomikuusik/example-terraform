# Applications (Developer edition+) and portfolios (Enterprise+). Separate from modules/platform
# because they reference projects, which the factory creates after the platform.
resource "sonarqube_application" "this" {
  for_each    = var.enabled.applications ? var.applications : {}
  key         = each.key
  name        = each.value.name
  description = each.value.description
  visibility  = each.value.visibility
  tags        = each.value.tags
  projects    = [for p in each.value.projects : var.projects[p]]
}

resource "sonarqube_portfolio" "this" {
  for_each       = var.enabled.portfolios ? var.portfolios : {}
  key            = each.key
  name           = each.value.name
  description    = each.value.description
  visibility     = each.value.visibility
  selection_mode = each.value.selection_mode
  regexp         = each.value.regexp
  tags           = each.value.tags
  applications   = [for a in each.value.applications : sonarqube_application.this[a].key]

  dynamic "selected_projects" {
    for_each = each.value.projects
    content {
      project_key = var.projects[selected_projects.value]
    }
  }
}
