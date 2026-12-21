resource "sonarqube_portfolio" "this" {
  for_each = var.portfolios

  key            = each.key
  name           = each.value.name
  description    = each.value.description
  visibility     = each.value.visibility
  selection_mode = each.value.selection_mode
  regexp         = each.value.regexp
  tags           = each.value.tags
  applications   = each.value.applications

  dynamic "selected_projects" {
    for_each = each.value.projects

    content {
      project_key = selected_projects.value
    }
  }
}
