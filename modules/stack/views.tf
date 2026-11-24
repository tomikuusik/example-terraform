# ⑥ VIEWS: applications and portfolios, from config/applications and config/portfolios. They list
# projects, so they reference the project modules (and are created after them).
resource "sonarqube_application" "this" {
  for_each    = var.views.applications
  key         = each.key
  name        = each.value.name
  description = each.value.description
  visibility  = each.value.visibility
  tags        = each.value.tags
  projects    = [for p in each.value.projects : module.project[p].key]
}

resource "sonarqube_portfolio" "this" {
  for_each       = var.views.portfolios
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
      project_key = module.project[selected_projects.value].key
    }
  }
}
