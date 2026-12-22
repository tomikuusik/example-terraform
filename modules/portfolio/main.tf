resource "sonarqube_portfolio" "this" {
  key            = var.key
  name           = var.portfolio.name
  description    = var.portfolio.description
  visibility     = var.portfolio.visibility
  selection_mode = var.portfolio.selection_mode
  regexp         = var.portfolio.regexp
  tags           = var.portfolio.tags
  applications   = var.portfolio.applications

  dynamic "selected_projects" {
    for_each = var.portfolio.projects

    content {
      project_key = selected_projects.value
    }
  }
}
