resource "sonarqube_portfolio" "this" {
  key            = var.key
  name           = var.name
  description    = var.description
  visibility     = var.visibility
  selection_mode = var.selection_mode
  regexp         = var.regexp
  tags           = var.tags
  applications   = var.applications

  dynamic "selected_projects" {
    for_each = var.projects

    content {
      project_key = selected_projects.value
    }
  }
}
